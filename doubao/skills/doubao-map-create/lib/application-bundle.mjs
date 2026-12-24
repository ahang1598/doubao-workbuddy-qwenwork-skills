import { createBackgroundNetwork } from '../runtime/background-network.mjs';
import { createOptionalPlaces } from '../runtime/optional-places.mjs';
import { readFile } from 'node:fs/promises';
import { Script } from 'node:vm';
import { checkRuntimeCompatibility, prepareGraph } from './engine.mjs';
import { deriveSource } from '../runtime/derive-source.mjs';
import { classifyFitGeometry } from '../runtime/fit-evidence.mjs';
import { resolveInitialCamera } from '../runtime/initial-camera.mjs';
import { classifyViewportEntries } from '../runtime/edge-navigation.mjs';
import { applyCompiledAppearance } from '../runtime/theme.mjs';
import { createSelectionController } from '../runtime/selection-controller.mjs';
import { createRouteFocus } from '../runtime/route-focus.mjs';
import { loadMapTelemetry } from '../runtime/telemetry-loader.mjs';
import { sha256Hex } from '../runtime/sha256.mjs';

// Public application code is independent of any map, task, credentials or title.
export async function applicationBundle() {
  const names = ['viewer.css', 'application-shell.template',
    'height-policy.js', 'loading-controller.js', 'browser-runtime.js', 'bootstrap.js', 'error.css'];
  const [css, shell, height, controller, runtime, bootstrap, errorCss] = await Promise.all(
    names.map(name => readFile(new URL('../runtime/' + name, import.meta.url), 'utf8')),
  );
  const helpers = { mapCreateBackgroundNetwork: createBackgroundNetwork, mapCreateOptionalPlaces: createOptionalPlaces, mapCreateRouteFocus: createRouteFocus, mapCreateInitialCamera: resolveInitialCamera,
    mapCreateApplyAppearance: applyCompiledAppearance,
    mapCreateViewportEntries: classifyViewportEntries,
    mapCreateClassifyFit: classifyFitGeometry,
    mapCreateSelectionController: createSelectionController,
    mapCreateCheckCompatibility: checkRuntimeCompatibility,
    mapCreatePrepareGraph: prepareGraph, mapCreateDeriveSource: deriveSource };
  const text = `(() => {
if (document.currentScript?.dataset.mapCreateCancelled === 'true' || document.documentElement.dataset.captureError || window.mapCreateBootstrapStart) return;
const style = document.createElement('style');
style.dataset.mapCreateApplication = 'true';
style.textContent = ${JSON.stringify(css + '\n' + errorCss)};
document.head.append(style);
const shell = document.createElement('template');
shell.innerHTML = ${JSON.stringify(shell)};
document.body.append(shell.content);
${height}
${controller}
const mapCreateSha256 = ${sha256Hex.toString()};
try {
  const manifest = JSON.parse(document.getElementById('map-create-manifest').textContent);
  if (manifest.telemetry && manifest.assets?.telemetry)
    (${loadMapTelemetry.toString()})(manifest.telemetry, {url: manifest.assets.telemetry.url,
      integrity: 'sha256-' + btoa(manifest.assets.telemetry.sha256.match(/../g).map(x => String.fromCharCode(parseInt(x, 16))).join(''))});
} catch { document.documentElement.dataset.telemetryState = 'unavailable'; }
window.mapCreateRunRuntime = () => {
${Object.entries(helpers).map(([key, value]) => `window.${key} = ${value.toString()};`).join('\n')}
${runtime}
};
${bootstrap}
})();\n`;
  new Script(text, { filename: 'map-application.js' });
  return text;
}
