import fs from 'node:fs';
import path from 'node:path';
import {types} from 'node:util';
import Ajv2020 from 'ajv/dist/2020.js';

const fail = (code, message) => { throw new Error(`${code}: ${message}`); };
const plainObject = (value) => value !== null && typeof value === 'object' && !Array.isArray(value) && [Object.prototype, null].includes(Object.getPrototypeOf(value));
const stableId = (value) => typeof value === 'string' && /^[a-z][a-z0-9_-]{0,63}$/.test(value);
const quote = (value) => JSON.stringify(value).replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');

// Validate without invoking getters, toJSON, or any other user-supplied code.
// Shared objects are valid JSON data; ancestor cycles and sparse arrays are not.
export function validateJsonData(value, label = 'value') {
  const ancestors = new Set();
  function visit(item, location) {
    if (item === null || typeof item === 'string' || typeof item === 'boolean') return;
    if (typeof item === 'number' && Number.isFinite(item)) return;
    if (typeof item !== 'object') fail('INVALID_JSON_DATA', `${location} must contain only finite JSON values.`);
    if (types.isProxy(item)) fail('INVALID_JSON_DATA', `${location} cannot be a Proxy.`);
    if (!Array.isArray(item) && !plainObject(item)) fail('INVALID_JSON_DATA', `${location} must be a plain JSON object or array.`);
    if (ancestors.has(item)) fail('INVALID_JSON_DATA', `${location} contains a circular reference.`);
    ancestors.add(item);
    const keys = Reflect.ownKeys(item);
    if (Array.isArray(item)) {
      if (keys.some((key) => typeof key !== 'string' || (key !== 'length' && (!/^(0|[1-9]\d*)$/.test(key) || !Number.isSafeInteger(Number(key)) || Number(key) >= item.length)))) fail('INVALID_JSON_DATA', `${location} has non-JSON array properties.`);
      for (let index = 0; index < item.length; index++) {
        const descriptor = Object.getOwnPropertyDescriptor(item, String(index));
        if (!descriptor || !descriptor.enumerable || !('value' in descriptor)) fail('INVALID_JSON_DATA', `${location}[${index}] is missing or is an accessor.`);
        visit(descriptor.value, `${location}[${index}]`);
      }
    } else {
      for (const key of keys) {
        if (typeof key !== 'string') fail('INVALID_JSON_DATA', `${location} has a symbol key.`);
        const descriptor = Object.getOwnPropertyDescriptor(item, key);
        if (!descriptor.enumerable || !('value' in descriptor)) fail('INVALID_JSON_DATA', `${location}[${quote(key)}] is not a plain enumerable data property.`);
        visit(descriptor.value, `${location}[${quote(key)}]`);
      }
    }
    ancestors.delete(item);
  }
  visit(value, label);
  return value;
}

function exactObject(value, allowed, required, code, label) {
  if (!plainObject(value)) fail(code, `${label} must be a JSON object.`);
  for (const key of Object.keys(value)) if (!allowed.includes(key)) fail(code, `${label}.${key} is not supported.`);
  for (const key of required) if (!Object.hasOwn(value, key)) fail(code, `${label}.${key} is required.`);
}

function relativePath(value, code, label) {
  if (typeof value !== 'string' || !value || value.startsWith('/') || /[\\:\u0000-\u001f?#]/.test(value) || value.split('/').some((part) => !part || part === '.' || part === '..')) {
    fail(code, `${label} must be a project-relative path, without URL, traversal, or backslashes.`);
  }
}

function contained(base, file) {
  const relative = path.relative(base, file);
  return relative !== '' && relative !== '..' && !relative.startsWith(`..${path.sep}`) && !path.isAbsolute(relative);
}

function localFile(root, baseName, relative, code, label) {
  const rootReal = fs.realpathSync(root);
  const base = path.join(root, baseName);
  let baseReal;
  let resolved;
  try {
    baseReal = fs.realpathSync(base);
    resolved = fs.realpathSync(path.join(base, relative));
  } catch {
    fail(code, `${label}: local ${baseName}/${relative} does not exist.`);
  }
  if (!contained(rootReal, baseReal) || !contained(baseReal, resolved) || !fs.statSync(resolved).isFile()) {
    fail(code, `${label} must be a regular file within this project's ${baseName}/; symlinks must not escape it.`);
  }
  return resolved;
}

const runtimeTypeScript = (file) => /\.tsx?$/.test(file) && !/\.d\.tsx?$/i.test(file);

function registeredModule(root, registration, renderer) {
  const code = 'INVALID_CUSTOM_MODULE';
  relativePath(registration.module, code, `${renderer}.module`);
  if (!registration.module.startsWith('src/') || !runtimeTypeScript(registration.module)) {
    fail(code, `${renderer}.module must name a .ts or .tsx runtime source under src/, not a declaration file.`);
  }
  const resolved = localFile(root, 'src', registration.module.slice(4), code, `${renderer}.module`);
  if (!runtimeTypeScript(resolved)) fail(code, `${renderer}.module resolves to a non-runtime TypeScript file.`);
  if (typeof registration.exportName !== 'string' || !/^[A-Za-z_$][A-Za-z0-9_$]*$/.test(registration.exportName)) {
    fail(code, `${renderer}.exportName must be a named TypeScript export identifier or 'default'.`);
  }
  // Preserve the registered extension: an extensionless import can resolve a
  // same-name .ts instead of the .tsx file that was actually validated.
  const importPath = path.relative(path.join(root, 'src', 'generated'), path.join(root, registration.module)).split(path.sep).join('/');
  return importPath.startsWith('.') ? importPath : `./${importPath}`;
}

// Traverse schema positions, not arbitrary data under const/default/examples.
// All references must stay in this schema. compile() never loads remote schemas.
function selfContainedSchema(schema, label) {
  if (typeof schema === 'boolean') return;
  if (!plainObject(schema)) fail('INVALID_CUSTOM_SCHEMA', `${label} must be a JSON Schema object or boolean.`);
  for (const key of ['$ref', '$dynamicRef', '$recursiveRef']) {
    if (Object.hasOwn(schema, key) && (typeof schema[key] !== 'string' || !schema[key].startsWith('#'))) fail('INVALID_CUSTOM_SCHEMA', `${label}.${key} must reference a local # fragment, not another document.`);
  }
  if (schema.$async === true) fail('INVALID_CUSTOM_SCHEMA', `${label} cannot be asynchronous.`);
  for (const key of ['$defs', 'definitions', 'properties', 'patternProperties', 'dependentSchemas']) {
    if (plainObject(schema[key])) for (const [name, child] of Object.entries(schema[key])) selfContainedSchema(child, `${label}.${key}[${quote(name)}]`);
  }
  for (const key of ['additionalProperties', 'unevaluatedProperties', 'propertyNames', 'items', 'contains', 'additionalItems', 'unevaluatedItems', 'not', 'if', 'then', 'else', 'contentSchema']) {
    if (Object.hasOwn(schema, key)) selfContainedSchema(schema[key], `${label}.${key}`);
  }
  for (const key of ['allOf', 'anyOf', 'oneOf', 'prefixItems']) {
    if (Array.isArray(schema[key])) schema[key].forEach((child, index) => selfContainedSchema(child, `${label}.${key}[${index}]`));
  }
  if (plainObject(schema.dependencies)) {
    for (const [name, child] of Object.entries(schema.dependencies)) if (!Array.isArray(child)) selfContainedSchema(child, `${label}.dependencies[${quote(name)}]`);
  }
}

function compilePropsSchema(schema, renderer) {
  validateJsonData(schema, `${renderer}.propsSchema`);
  selfContainedSchema(schema, `${renderer}.propsSchema`);
  try {
    const ajv = new Ajv2020({allErrors: true, strictSchema: true, strictTypes: false, strictTuples: false, strictRequired: false, allowUnionTypes: true, ownProperties: true, coerceTypes: false, useDefaults: false, removeAdditional: false});
    return ajv.compile(schema);
  } catch (error) {
    fail('INVALID_CUSTOM_SCHEMA', `${renderer}: ${error.message}`);
  }
}

function generatedSource(rendererIds, modules) {
  const lines = [
    '// Generated from custom-renderers.json; edit the registrations and source modules.',
    'import type {CustomRendererMap} from "../custom-types";',
  ];
  rendererIds.forEach((id, index) => {
    const {importPath, exportName} = modules.get(id);
    lines.push(exportName === 'default'
      ? `import CustomRenderer${index} from ${quote(importPath)};`
      : `import {${exportName} as CustomRenderer${index}} from ${quote(importPath)};`);
  });
  lines.push('', 'export const customRenderers = {');
  rendererIds.forEach((id, index) => lines.push(`  ${quote(id)}: CustomRenderer${index},`));
  lines.push('} satisfies CustomRendererMap;', '');
  return lines.join('\n');
}

export function prepareCustomRenderers(root, plan) {
  if (!Array.isArray(plan?.scenes)) fail('INVALID_CUSTOM_PLAN', 'plan.scenes must be an array.');
  const customScenes = plan.scenes.filter((scene) => scene?.visual?.kind === 'custom');
  if (customScenes.length === 0) return {source: generatedSource([], new Map()), rendererIds: []};
  const registryFile = path.join(root, 'custom-renderers.json');
  if (!fs.existsSync(registryFile)) fail('MISSING_CUSTOM_REGISTRY', 'Custom scenes require custom-renderers.json and a task-authored source module.');
  let registry;
  try { registry = JSON.parse(fs.readFileSync(registryFile, 'utf8')); }
  catch (error) { fail('INVALID_CUSTOM_REGISTRY', `custom-renderers.json: ${error.message}`); }
  exactObject(registry, ['schemaVersion', 'renderers'], ['schemaVersion', 'renderers'], 'INVALID_CUSTOM_REGISTRY', 'registry');
  if (registry.schemaVersion !== 1 || !plainObject(registry.renderers)) fail('INVALID_CUSTOM_REGISTRY', 'Use schemaVersion=1 and a renderers object.');
  const rendererIds = [...new Set(customScenes.map((scene) => scene.visual.renderer))].sort();
  const modules = new Map();
  for (const id of rendererIds) {
    if (!stableId(id)) fail('INVALID_CUSTOM_RENDERER', 'visual.renderer must be a stable lowercase identifier (letters, digits, - and _).');
    if (!Object.hasOwn(registry.renderers, id)) fail('UNKNOWN_CUSTOM_RENDERER', `No registration for '${id}'. Author and register a local renderer; no preset fallback is selected.`);
    const registration = registry.renderers[id];
    exactObject(registration, ['module', 'exportName', 'propsSchema'], ['module', 'exportName', 'propsSchema'], 'INVALID_CUSTOM_REGISTRY', `renderers[${quote(id)}]`);
    const importPath = registeredModule(root, registration, id);
    modules.set(id, {importPath, exportName: registration.exportName, validate: compilePropsSchema(registration.propsSchema, id)});
  }
  for (const scene of customScenes) {
    const visual = scene.visual;
    const label = `scene ${quote(scene.id ?? '(unnamed)')}`;
    validateJsonData(visual.props, `${label}.visual.props`);
    if (!plainObject(visual.props)) fail('INVALID_CUSTOM_PROPS', `${label}: props must be a JSON object.`);
    const validate = modules.get(visual.renderer).validate;
    if (!validate(visual.props)) {
      const details = validate.errors.map((error) => `${error.instancePath || '/'} ${error.message}`).join('; ');
      fail('INVALID_CUSTOM_PROPS', `${label}, renderer '${visual.renderer}': ${details}`);
    }
    if (visual.assets !== undefined) {
      validateJsonData(visual.assets, `${label}.visual.assets`);
      if (!Array.isArray(visual.assets)) fail('INVALID_CUSTOM_ASSET', `${label}.visual.assets must be an array of paths relative to public/.`);
      for (const asset of visual.assets) {
        relativePath(asset, 'INVALID_CUSTOM_ASSET', `${label}.visual.assets`);
        const file = localFile(root, 'public', asset, 'INVALID_CUSTOM_ASSET', `${label}.visual.assets`);
        if (fs.statSync(file).size === 0) fail('INVALID_CUSTOM_ASSET', `${label}: public/${asset} is empty.`);
      }
    }
  }
  return {source: generatedSource(rendererIds, modules), rendererIds};
}
