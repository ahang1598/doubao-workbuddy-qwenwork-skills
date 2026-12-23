// Parse only. No module loading, evaluation or emulation of Plot transforms.
// Limit advice to direct calls with known bindings. Leave reducers,
// custom rendering and ambiguous channels alone.
import { readFileSync } from "node:fs";
import { parse } from "./acorn.mjs";

const mark =
  /^(?:area[XY]?|arrow|bar[XY]|cell[XY]?|dot[XY]?|line[XY]?|link|rect[XY]?|rule[XY]|text[XY]?|tick[XY])$/;
const position = /^(?:f[xy]|[xy][12]?)$/;
// Matched against the pinned Plot source in check.test.mjs.
const symbols = new Set(
  "asterisk circle cross diamond diamond2 hexagon plus square square2 star times triangle triangle2 wye".split(
    " ",
  ),
);
// Stock Plot accepts these bare names as constant colors. Keep the list
// tied to the installed version like symbols above. Leave hex and possible
// CSS functions alone instead of implementing another paint parser.
const colors = new Set(
  `none currentcolor transparent aliceblue antiquewhite aqua aquamarine
   azure beige bisque black blanchedalmond blue blueviolet brown burlywood
   cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan
   darkblue darkcyan darkgoldenrod darkgray darkgreen darkgrey darkkhaki
   darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon
   darkseagreen darkslateblue darkslategray darkslategrey darkturquoise
   darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue firebrick
   floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray
   green greenyellow grey honeydew hotpink indianred indigo ivory khaki
   lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral
   lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey lightpink
   lightsalmon lightseagreen lightskyblue lightslategray lightslategrey
   lightsteelblue lightyellow lime limegreen linen magenta maroon
   mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen
   mediumslateblue mediumspringgreen mediumturquoise mediumvioletred
   midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive
   olivedrab orange orangered orchid palegoldenrod palegreen paleturquoise
   palevioletred papayawhip peachpuff peru pink plum powderblue purple
   rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown
   seagreen seashell sienna silver skyblue slateblue slategray slategrey
   snow springgreen steelblue tan teal thistle tomato turquoise violet wheat
   white whitesmoke yellow`.split(/\s+/),
);
const key = (p) => (p.computed ? undefined : p.key?.name ?? p.key?.value);

function properties(node) {
  if (node?.type !== "ObjectExpression") return;
  const fields = new Map();
  for (const p of node.properties) {
    const name = key(p);
    if (name == null || name === "__proto__" || p.kind !== "init") return;
    fields.set(String(name), p.value);
  }
  return fields;
}

function maps(node) {
  return (
    node?.type === "CallExpression" &&
    !node.callee.computed &&
    node.callee.property?.name === "map"
  );
}

function mappedRow(data) {
  const fn = maps(data) && data.arguments[0];
  if (fn?.type === "ArrowFunctionExpression" && !fn.async) return fn.body;
}

function fieldsOf(data) {
  let rows = data?.elements;
  // A fresh array avoids assuming what a custom .map returns. Check the
  // returned object with the same key and escape rules as literal rows.
  if (maps(data) && data.callee.object.type === "ArrayExpression") {
    const input = data.callee.object.elements;
    if (!input.length || input.some((d) => !d || d.type === "SpreadElement"))
      return;
    rows = [mappedRow(data)];
  }
  if (!rows?.length) return;
  const fields = new Set();
  for (const row of rows) {
    const entries = properties(row);
    if (!entries) return;
    for (const name of entries.keys()) fields.add(name);
  }
  return fields;
}

// New inline charts import Plot directly. Pages and older saved fragments
// can still bind the same namespace through an import map.
function isPlotModule(value) {
  return (
    value === "visualize:plot" ||
    /^https:\/\/persistent\.oaistatic\.com\/plugins\/visualize\/charts\/(?:[a-f0-9]{64}|\d+\.\d+\.\d+(?:-alpha\.\d+)?)\/plot\.js$/.test(
      value,
    )
  );
}

function plotImport(node) {
  if (node?.type !== "AwaitExpression") return false;
  let arg = node.argument;
  // Dashboard starters keep the table when the optional plot cannot load.
  if (
    arg.type === "CallExpression" &&
    !arg.callee.computed &&
    arg.callee.property?.name === "catch" &&
    arg.arguments[0]?.type === "ArrowFunctionExpression" &&
    arg.arguments[0].body.value === null
  )
    arg = arg.callee.object;
  if (
    arg.operator === "??" &&
    arg.left.object?.name === "globalThis" &&
    arg.left.property?.value === "visualize:plot"
  )
    arg = arg.right;
  return arg.type === "ImportExpression" && isPlotModule(arg.source.value);
}

function bindings(body) {
  const names = new Map();
  const pages = new Set();
  for (const item of body) {
    if (
      item.type === "ImportDeclaration" &&
      (item.source.value === "visualize:dashboard" ||
        /^https:\/\/persistent\.oaistatic\.com\/plugins\/visualize\/charts\/\d+\.\d+\.\d+\/dashboard\.js$/.test(
          item.source.value,
        ))
    )
      for (const spec of item.specifiers)
        if (spec.imported?.name === "DashboardPage") pages.add(spec.local.name);
  }
  const bind = (id, value) => {
    if (id.type === "Identifier") names.set(id.name, { id, value });
  };
  for (const item of body) {
    if (item.type === "ImportDeclaration" && isPlotModule(item.source.value)) {
      for (const spec of item.specifiers) {
        if (spec.type === "ImportNamespaceSpecifier") bind(spec.local, "*");
        if (spec.type === "ImportSpecifier")
          bind(spec.local, spec.imported.name);
      }
    }
    if (item.type !== "VariableDeclaration" || item.kind !== "const") continue;
    for (const { id, init } of item.declarations) {
      const fields = fieldsOf(init);
      if (fields) bind(id, fields);
      if (
        init?.type === "CallExpression" &&
        !init.callee.computed &&
        init.callee.property?.name === "plots" &&
        pages.has(init.callee.object.name) &&
        init.arguments[0]?.type === "ImportExpression" &&
        isPlotModule(init.arguments[0].source.value) &&
        id.type === "Identifier"
      ) {
        names.set(id.name, { id, value: "*", page: true });
        continue;
      }
      if (!plotImport(init)) continue;
      if (id.type === "ObjectPattern") {
        for (const p of id.properties) if (key(p)) bind(p.value, key(p));
      } else bind(id, "*");
    }
  }
  return names;
}

// Reuse this for a direct channel read and for a read-only projection
// such as rows.map(d => d.name) in a scale domain.
function datumField(fn) {
  const read = fn?.body;
  if (
    fn?.type !== "ArrowFunctionExpression" ||
    fn.async ||
    !fn.params.length ||
    fn.params.some((p) => p.type !== "Identifier") ||
    read.type !== "MemberExpression" ||
    read.object.name !== fn.params[0].name
  )
    return;
  if (read.computed) return read.property.value;
  if (read.property.type === "Identifier") return read.property.name;
}

// Warn about known interactions in the pinned Plot version. Do not
// rewrite the mark or try to predict layout from unexecuted source.
function checkOptions(name, options, report) {
  for (const key of ["dx", "dy"]) {
    const offset = options.get(key);
    if (
      offset?.type === "ArrowFunctionExpression" ||
      offset?.type === "FunctionExpression"
    )
      report(
        offset.loc.start,
        `Plot.${name} expects one numeric ${key} offset in pixels for the whole mark. To vary the offset by row, use separate filtered marks.`,
        "scalar-offset",
      );
  }
  const stroke = options.get("stroke");
  if (
    name.startsWith("text") &&
    typeof stroke?.value === "string" &&
    stroke.value.toLowerCase() !== "none" &&
    !options.has("fill") &&
    !options.has("channels")
  ) {
    const zero = options.get("strokeWidth")?.value === 0;
    report(
      stroke.loc.start,
      zero
        ? "A stroke suppresses Plot's default text fill. With zero stroke width the text can disappear. Remove the stroke or specify a fill."
        : "A stroke turns off Plot's default text fill. For a halo also set fill:'var(--viz-label-ink,currentColor)'. For outlines alone use fill:'none'.",
      zero ? "invisible-text" : "text-fill",
    );
  }
  if (!/^(bar|area)[XY]$/.test(name)) return;
  const axis = name.at(-1).toLowerCase();
  if (
    options.has(axis + "1") ||
    options.has(axis + "2") ||
    options.has("interval") ||
    (name.startsWith("bar") && properties(options.get(axis))?.has("interval"))
  )
    return;
  for (const key of ["x", "y"]) {
    const value = options.get(key);
    const descriptor = properties(value);
    if (descriptor?.has("value") && !descriptor.has("transform"))
      report(
        value.loc.start,
        `Plot's implicit stack can lose the wrapped ${key} channel. Pass the field or accessor directly and put any label on the scale.`,
        "stack-channel",
      );
  }
  if (name.startsWith("bar")) checkShareTitle(options, options, report);
}

function checkShareTitle(stack, options, report) {
  const title = options.get("title"),
    tip = options.get("tip");
  if (
    ["normalize", "expand"].includes(stack.get("offset")?.value) &&
    title &&
    title.value !== null &&
    tip &&
    tip.value !== false &&
    tip.value !== null
  ) {
    report(
      title.loc.start,
      "The mark title replaces the live share and count. Omit it to show both. If annotations depend on the full stack, use color:{legend:false} and a separate Plot.legend.",
      "share-title",
    );
  }
}

function literalValue(node) {
  return node.type === "TemplateLiteral" && !node.expressions.length
    ? node.quasis[0].value.cooked
    : node.value;
}

// Plot groups line and area paths by ariaLabel. Even a computed string
// names a field. Leave possible field matches and explicit channels alone.
function pathLabel(name, options, fields) {
  const label = options.get("ariaLabel");
  if (!label || !/^(line|area)[XY]?$/.test(name) || options.has("channels"))
    return;
  const literal = literalValue(label);
  if (typeof literal === "string")
    return fields instanceof Set &&
      !fields.has(literal) &&
      !(literal in Object.prototype)
      ? label
      : undefined;

  // Interpolated prose often describes the whole path. For opaque data
  // keep ordinary computed keys like "label" + i quiet. A field can also
  // contain spaces, so this is always a reminder and never a rewrite.
  const parts =
    label.type === "TemplateLiteral"
      ? label.quasis.map((q) => q.value.cooked)
      : label.type === "BinaryExpression" && label.operator === "+"
        ? [label.left.value, label.right.value]
        : [];
  if (
    parts.some(
      (part) =>
        typeof part === "string" &&
        /\s/.test(part) &&
        (!(fields instanceof Set) ||
          ![...fields].some((key) => key.includes(part))),
    )
  )
    return label;
}

function numericLiteral(node) {
  return node?.type === "UnaryExpression" &&
    node.operator === "-" &&
    Number.isFinite(node.argument.value)
    ? -node.argument.value
    : node?.value;
}

// When supplied, the cross-axis channel of a tick requires a band
// scale. Numeric domain endpoints then name categories, not bounds.
function checkTick(name, options, plot, report) {
  const band = name === "tickY" ? "x" : "y";
  const axis = name.at(-1).toLowerCase();
  const dimension = ["length", "bandwidth"].find((k) => options.has(k));
  if (!dimension) {
    const channel = options.get(band);
    if (!channel || channel.value === null || options.has("channels")) return;
    const scale = properties(plot?.get(band));
    const domain = scale?.get("domain")?.elements?.map(numericLiteral);
    const ticks = scale?.get("ticks")?.elements?.map(numericLiteral);
    if (
      scale?.has("type") ||
      domain?.length !== 2 ||
      !domain.every(Number.isFinite) ||
      !ticks?.length ||
      !ticks.every(Number.isFinite) ||
      !ticks.some((t) => !domain.includes(t))
    )
      return;
  }
  const reason = dimension ? `Plot.${name} ignores ${dimension}. ` : "";
  report(
    options.get(dimension ?? band).loc.start,
    `${reason}Supplying ${band} to Plot.${name} requests a band scale, which can hide measurements on a numeric domain. For capped intervals use Plot.rule${band.toUpperCase()} with ${axis}1, ${axis}2 and marker:"tick".`,
    dimension ? "tick-length" : "tick-domain",
  );
}

// Plot treats an explicit list as the complete set of bin edges. A
// separate domain does not add endpoints. Leave dynamic bins alone.
function checkBinEdges(name, options, report) {
  if (!options || customMark(options)) return;
  const channel = options.get(name.at(-1).toLowerCase());
  if (channel?.type === "ObjectExpression") return;
  const domain = options.get("domain")?.elements;
  const edges = options.get("thresholds")?.elements;
  if (domain?.length !== 2 || !edges?.length) return;
  const [lo, hi] = domain.map(numericLiteral);
  const values = edges.map(numericLiteral);
  if (
    Number.isFinite(lo) &&
    Number.isFinite(hi) &&
    lo < hi &&
    values.every((v, i) => Number.isFinite(v) && (!i || v > values[i - 1])) &&
    (values[0] > lo || values.at(-1) < hi)
  )
    report(
      options.get("thresholds").loc.start,
      `Plot.${name} uses thresholds as all bin edges. To cover the domain, include both endpoints and check that counts sum to the expected total.`,
      "bin-edges",
    );
}

function customMark(options) {
  return ["transform", "initializer", "render"].some((k) => options?.has(k));
}

// Recognize direct locale formatters and a single const reference. Never
// invoke a callback or infer the text width of arbitrary formatted values.
function dateFormatOptions(fmt, constants) {
  const resolve = (node) =>
    node?.type === "Identifier" ? constants.get(node.name) : node;
  const fn = resolve(fmt);
  if (
    fn?.type !== "ArrowFunctionExpression" ||
    fn.async ||
    fn.params.length !== 1 ||
    fn.params[0].type !== "Identifier"
  )
    return;
  const {
    body,
    params: [param],
  } = fn;
  if (body.type !== "CallExpression" || body.callee.computed) return;
  const { object, property } = body.callee;
  if (
    object?.name === param.name &&
    ["toLocaleDateString", "toLocaleTimeString"].includes(property?.name)
  )
    return properties(body.arguments[1]);
  if (
    property?.name !== "format" ||
    body.arguments[0]?.name !== param.name ||
    param.name === object?.name ||
    param.name === "Intl" ||
    constants.has("Intl")
  )
    return;
  const intl = resolve(object);
  if (
    intl?.type === "NewExpression" &&
    !intl.callee.computed &&
    intl.callee.object?.name === "Intl" &&
    intl.callee.property?.name === "DateTimeFormat"
  )
    return properties(intl.arguments[1]);
}

// Large margins can crowd even a few custom labels on phones. Tick
// counts are hints, so keep both overlap checks advisory.
function checkAxisLabels(plot, constants, report) {
  const x = properties(plot?.get("x"));
  const ticks = x?.get("ticks")?.value;
  if (
    !Number.isInteger(ticks) ||
    ticks < 5 ||
    plot.has("width") ||
    plot.has("axis") ||
    x.has("axis") ||
    x.has("tickRotate")
  )
    return;
  const fmt = x.get("tickFormat");
  if (fmt?.type === "ArrowFunctionExpression") {
    const margin = (key) => (plot.has(key) ? numericLiteral(plot.get(key)) : 0);
    const left = margin("marginLeft");
    const right = margin("marginRight");
    if (
      Number.isFinite(left) &&
      Number.isFinite(right) &&
      left + right >= 150
    ) {
      report(
        fmt.loc.start,
        "Large side margins may crowd x labels on phones. Keep tickFormat and omit x.ticks. If labels still overlap or every tick matters, use a wider chart in a horizontally scrollable parent.",
        "narrow-axis",
      );
      return;
    }
  }
  if (ticks < 8 || !["utc", "time"].includes(x.get("type")?.value)) return;
  const options = dateFormatOptions(fmt, constants);
  if (!options) return;
  const numeric = (key) =>
    ["numeric", "2-digit"].includes(options.get(key)?.value);
  const date =
    ["long", "short"].includes(options.get("month")?.value) && numeric("day");
  if (date || (numeric("hour") && numeric("minute")))
    report(
      fmt.loc.start,
      "These time labels may overlap on phones. Use fewer ticks to keep a local time or required format. Otherwise let Plot format the axis and show exact dates on hover.",
      "dense-dates",
    );
}

// Plot scales fractional inputs by 100 before applying an explicit domain.
// A shared scale often comes from a leading spread in several mounts.
// Keep this advisory local and let later properties override the defaults.
function unitPercentDomain(options, plot, locals) {
  if (options?.type !== "ObjectExpression") return;
  let defaults;
  if (!plot) {
    const [first, ...rest] = options.properties;
    if (first?.type !== "SpreadElement") return;
    defaults = properties(locals.get(first.argument.name));
    plot = properties({ ...options, properties: rest });
    if (!plot) return;
  }
  for (const axis of ["x", "y"]) {
    const scale = properties(plot.get(axis) ?? defaults?.get(axis));
    const domain = scale?.get("domain")?.elements;
    if (
      scale?.get("percent")?.value === true &&
      !scale.has("transform") &&
      domain?.length === 2 &&
      domain[0]?.value === 0 &&
      domain[1]?.value === 1
    )
      return scale.get("domain");
  }
}

function inspect(program, report) {
  const names = bindings(program.body);
  if (!names.size) return;
  const allowed = new Set();
  const calls = new Map();
  const plotByMark = new Map();
  function visit(node, locals = new Map()) {
    // Keep mapped rows and shared scale options in their own block.
    // Use these initializers only for conditional advice.
    if (
      node.type === "BlockStatement" ||
      node.type === "StaticBlock" ||
      node.type.includes("Function") ||
      node.type.startsWith("For") ||
      node.type === "SwitchStatement"
    )
      locals = new Map();
    if (node.type === "VariableDeclaration" && node.kind === "const") {
      for (const { id, init } of node.declarations) {
        if (
          id.type === "Identifier" &&
          (maps(init) || init?.type === "ObjectExpression")
        )
          locals.set(id.name, init);
      }
    }
    if (node.type === "CallExpression") {
      const callee = node.callee;
      const member = callee.type === "MemberExpression" && !callee.computed;
      const binding = names.get((member ? callee.object : callee).name);
      const name = member
        ? binding?.value === "*" && callee.property.name
        : binding?.value;
      // Only normalize an axis suffix. Plot also exports classes like BarY.
      const spelling =
        member && typeof name === "string" && !node.optional
          ? name.replace(/[xy]$/, (axis) => axis.toUpperCase())
          : name;
      const single = mark.test(spelling);
      if (
        binding &&
        (single ||
          [
            "plot",
            "marks",
            "mount",
            "stackX",
            "stackY",
            "binX",
            "binY",
          ].includes(name))
      ) {
        allowed.add(callee.object ?? callee);
        // A custom transform can mutate rows shared with a sibling mark.
        const opts = single ? properties(node.arguments[1]) : null;
        const custom = customMark(opts);
        if (single && !custom) allowed.add(node.arguments[0]);
        let domain;
        if (name === "plot" || name === "mount") {
          let options = node.arguments[name === "plot" ? 0 : 1];
          // The Page adapter passes the actual Plot module to this builder.
          if (
            binding.page &&
            name === "mount" &&
            options?.type === "ArrowFunctionExpression" &&
            options.params[0]?.name === binding.id.name
          ) {
            allowed.add(options.params[0]);
            options = options.body;
          }
          const plot = properties(options);
          domain = unitPercentDomain(options, plot, locals);
          for (const mark of plot?.get("marks")?.elements ?? []) {
            const mapped =
              mark?.type === "SpreadElement" && maps(mark.argument);
            const call = mapped ? mark.argument.arguments[0]?.body : mark;
            if (call?.type === "CallExpression")
              plotByMark.set(call, { binding, plot });
          }
        }
        const data = node.arguments[0];
        const hint =
          opts?.has("ariaLabel") &&
          properties(mappedRow(locals.get(data?.name) ?? data));
        calls.set(node, {
          returnsMark: single || name === "marks",
          binding,
          name,
          spelling,
          opts: custom ? null : opts,
          domain,
          labelKeys: hint && new Set(hint.keys()),
        });
      }
      if (maps(node) && typeof datumField(node.arguments[0]) === "string")
        allowed.add(callee.object);
    }
    if (node.type === "MemberExpression") {
      if (
        names.get(node.object.name)?.value === "*" ||
        (!node.computed && node.property.name === "length")
      )
        allowed.add(node.object);
      if (!node.computed) allowed.add(node.property);
    }
    if (node.type === "Property" && !node.computed && node.key !== node.value)
      allowed.add(node.key);
    if (node.type === "ImportSpecifier") allowed.add(node.imported);
    if (node.type === "Identifier") {
      const ref = names.get(node.name);
      if (ref && node !== ref.id && !allowed.has(node)) ref.uncertain = true;
    }
    for (const child of Object.values(node)) {
      if (Array.isArray(child)) {
        for (const item of child) if (item?.type) visit(item, locals);
      } else if (child?.type) visit(child, locals);
    }
  }
  visit(program);
  // Only bare top-level calls discard the result unambiguously here.
  function known(node) {
    const call = calls.get(node);
    if (call && !call.binding.uncertain) return call;
  }
  let lastHost;
  const mounted = new Set();
  const constants = new Map();
  for (const stmt of program.body) {
    if (stmt.type === "VariableDeclaration" && stmt.kind === "const")
      for (const { id, init } of stmt.declarations)
        if (id.type === "Identifier") constants.set(id.name, init);
    const { expression } = stmt;
    const callee = expression?.type === "CallExpression" && expression.callee;
    const method = known(expression)?.name;
    if (method === "mount")
      checkAxisLabels(properties(expression.arguments[1]), constants, report);
    if (
      method === "plot" ||
      (!callee?.computed &&
        callee?.property?.name === "plot" &&
        known(callee.object)?.returnsMark)
    )
      report(
        callee.loc.start,
        "This call discards the chart. Append the returned node to a container or use Plot.mount.",
        "discarded-chart",
      );
    const target = expression?.arguments?.[0];
    const host =
      method === "mount" && target?.type === "Identifier"
        ? target.name
        : undefined;
    if (host && host === lastHost)
      report(
        target.loc.start,
        "Plot.mount replaces the preceding chart in this container. Give simultaneous charts separate containers.",
        "replaced-chart",
      );
    // A mount owns its children for the lifetime of the chart. Restrict
    // this hint to direct statements on the same constant in this module.
    if (host && constants.has(host)) mounted.add(host);
    if (
      callee?.type === "MemberExpression" &&
      !callee.computed &&
      ["append", "appendChild", "prepend"].includes(callee.property.name) &&
      expression.arguments.length &&
      mounted.has(callee.object.name)
    ) {
      mounted.delete(callee.object.name);
      report(
        callee.loc.start,
        "Plot.mount replaces its container’s children on redraw. Added charts or controls can disappear on resize. Put them beside the mounted container.",
        "mounted-children",
      );
    }
    lastHost = host;
  }
  let warnedLabel = false;
  let warnedInset = false;
  const warnedDomains = new Set();
  for (const [
    node,
    { binding, name, spelling, opts, labelKeys, domain },
  ] of calls) {
    if (binding.uncertain) continue;
    if (spelling !== name) {
      report(
        node.callee.property.loc.start,
        `Check the spelling of ${name}. Did you mean ${binding.id.name}.${spelling}?`,
        "mark-spelling",
      );
      continue;
    }
    if (domain && !warnedDomains.has(domain)) {
      warnedDomains.add(domain);
      report(
        domain.loc.start,
        'With percent:true, [0,1] spans only 0% to 1%. For 0% to 100%, use [0,100] or keep fractional values and replace percent:true with tickFormat:"%".',
        "percent-domain",
      );
    }
    if (name === "binX" || name === "binY")
      checkBinEdges(name, properties(node.arguments[1]), report);
    // A native stack can take one combined options object or separate
    // stack and mark options. Only inspect the direct, matching bar call.
    const [data, transform] = node.arguments;
    if (
      (name === "barX" || name === "barY") &&
      known(transform)?.name === "stack" + name.at(-1)
    ) {
      const args = transform.arguments;
      const stack = properties(args[0]);
      const options = args.length === 1 ? stack : properties(args[1]);
      if (stack && options && args.length <= 2 && !customMark(options))
        checkShareTitle(stack, options, report);
    }
    if (!opts) continue;
    if (name === "tickX" || name === "tickY") {
      const owner = plotByMark.get(node);
      checkTick(
        name,
        opts,
        owner?.binding.uncertain ? null : owner?.plot,
        report,
      );
    }
    const inset = opts.get("inset");
    if (
      !warnedInset &&
      (name === "barX" || name === "barY") &&
      Number.isFinite(inset?.value) &&
      inset.value > 0 &&
      // Spacing overrides on the category axis still trim both value ends.
      !(name === "barX"
        ? opts.has("insetLeft") || opts.has("insetRight")
        : opts.has("insetTop") || opts.has("insetBottom"))
    ) {
      warnedInset = true;
      report(
        inset.loc.start,
        "An all-side inset shortens bars and can hide small values. For category spacing alone, use insetTop and insetBottom on barX, or insetLeft and insetRight on barY.",
        "bar-inset",
      );
    }
    checkOptions(name, opts, report);
    const ref = names.get(data?.name);
    const fields = ref?.value ?? fieldsOf(data);
    // Escaped rows may gain keys, so give conditional advice even here.
    const label = !warnedLabel && pathLabel(name, opts, labelKeys ?? fields);
    if (label) {
      report(
        label.loc.start,
        'Check ariaLabel on every mark, including options with spreads. Keep real field names. A missing field can hide a line or area. For fixed text use ariaLabel: () => "Actual".',
        "path-label",
      );
      warnedLabel = true;
    }
    for (const [channel, value] of opts) {
      const paint = channel === "fill" || channel === "stroke";
      if (channel === "fill" && /^(rule|tick)[XY]$/.test(name)) continue;
      // Extra channels override style channels, including title.
      if ((paint || channel === "title") && opts.has("channels")) {
        const extra = properties(opts.get("channels"));
        if (!extra || extra.has(channel)) continue;
      }
      if (paint) {
        // Offer a remedy for this common CSS function even on unknown rows.
        const color = literalValue(value);
        if (
          typeof color === "string" &&
          /^light-dark\([\s\S]*\)$/i.test(color.trim()) &&
          !(fields instanceof Set && fields.has(color))
        )
          report(
            value.loc.start,
            `Plot reads a bare light-dark(...) ${channel} as a field name, which can hide marks. For a constant use a CSS variable or a one-line rgb(from light-dark(red, blue) r g b).`,
            "paint-field",
          );
      }
      if (ref?.uncertain || !(fields instanceof Set)) continue;
      const descriptor = properties(value);
      if (descriptor?.has("transform")) continue;
      const literal = descriptor?.get("value") ?? value;
      const bare = literalValue(literal);
      // Wrapped strings and accessors name data even when the key is a color.
      if (
        paint &&
        !descriptor &&
        typeof bare === "string" &&
        (/^\s*#|\(/.test(bare) || colors.has(bare.trim().toLowerCase()))
      )
        continue;
      const field = bare ?? datumField(literal);
      if (
        typeof field !== "string" ||
        field in Object.prototype ||
        fields.has(field)
      )
        continue;
      if (channel === "symbol" && name.startsWith("dot")) {
        if (
          !descriptor &&
          typeof bare === "string" &&
          symbols.has(field.toLowerCase())
        )
          continue;
      } else if (
        !paint &&
        !position.test(channel) &&
        channel !== "title" &&
        !(channel === "text" && name.startsWith("text"))
      )
        continue;
      report(
        literal.loc.start,
        `Plot.${name} reads ${JSON.stringify(field.slice(0, 64))} for ${channel}, but no declared row has that field.`,
      );
    }
  }
}

const scripts = JSON.parse(readFileSync(0, "utf8"));
const diagnostics = [];
for (const [i, { source, type, offset = 0 }] of scripts.entries()) {
  const location = ({ line, column }) =>
    (scripts.length > 1 ? `Script ${i + 1}, line ` : "Line ") +
    `${Math.max(1, line - offset)}, column ${column + 1}. `;
  let program;
  try {
    program = parse(source, {
      ecmaVersion: "latest",
      sourceType: type,
      locations: true,
    });
  } catch (error) {
    if (!(error instanceof SyntaxError) || !error.loc) throw error;
    diagnostics.push({
      severity: "error",
      code: "syntax",
      message: location(error.loc) + error.message.replace(/ \(\d+:\d+\)$/, ""),
    });
    break;
  }
  inspect(program, (position, message, code = "missing-field") => {
    if (diagnostics.length < 5)
      diagnostics.push({
        severity: "warning",
        code,
        message: location(position) + message,
      });
  });
}
process.stdout.write(JSON.stringify(diagnostics));
