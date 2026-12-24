// Adapted from the user-provided doubao-explainer-video-1.0.3 package, three-layout.mjs.
// Isolated adapter; no backend, release checks or example scripts are imported.
import {Box3, Quaternion, Vector3} from 'three';

const SVG_NS = 'http://www.w3.org/2000/svg';
const EPSILON = 1e-7;
const point2 = value => Array.isArray(value) ? {x: value[0], y: value[1]} : {x: value?.x ?? 0, y: value?.y ?? 0};
const point3 = value => Array.isArray(value) ? new Vector3(...value) : new Vector3(value?.x ?? 0, value?.y ?? 0, value?.z ?? 0);
const plain3 = value => ({x: value.x, y: value.y, z: value.z});

function validViewport(value) {
  const viewport = {x: value?.x ?? 0, y: value?.y ?? 0, width: value?.width, height: value?.height};
  if (!Object.values(viewport).every(Number.isFinite) || viewport.width <= 0 || viewport.height <= 0) {
    throw new RangeError('Viewport must have finite CSS-pixel x/y and positive width/height.');
  }
  return viewport;
}

function refreshCamera(camera) {
  if (!camera?.isCamera) throw new TypeError('A Three.js camera is required.');
  camera.updateProjectionMatrix?.();
  camera.updateWorldMatrix(true, false);
}

/** Local object anchor -> world -> camera -> NDC -> stage CSS pixels.
 * The viewport origin is TOP LEFT, in the overlay container's CSS coordinate system.
 * Canvas drawing-buffer dimensions and devicePixelRatio are deliberately never used.
 */
export function projectAnchor({object, anchor = [0, 0, 0], camera, viewport}) {
  const view = validViewport(viewport);
  refreshCamera(camera);
  const local = point3(typeof anchor === 'function' ? anchor() : anchor);
  const world = local.clone();
  if (object) {
    object.updateWorldMatrix(true, false);
    world.applyMatrix4(object.matrixWorld);
  }
  const cameraPoint = world.clone().applyMatrix4(camera.matrixWorldInverse);
  const depth = -cameraPoint.z;
  const ndc = cameraPoint.clone().applyMatrix4(camera.projectionMatrix);
  const x = view.x + (ndc.x + 1) * view.width / 2;
  const y = view.y + (1 - ndc.y) * view.height / 2;
  let reason = 'visible';
  if (![...local, ...world, ...cameraPoint, ...ndc, x, y].every(Number.isFinite)) reason = 'non-finite';
  else if (depth <= 0) reason = 'behind-camera';
  else if (depth < camera.near - EPSILON) reason = 'near-clip';
  else if (depth > camera.far + EPSILON) reason = 'far-clip';
  else if (ndc.x < -1 - EPSILON || ndc.x > 1 + EPSILON || ndc.y < -1 - EPSILON || ndc.y > 1 + EPSILON) reason = 'outside-viewport';
  for (let parent = object; parent; parent = parent.parent) {
    if (!parent.visible) { reason = 'object-hidden'; break; }
  }
  return {x, y, visible: reason === 'visible', reason, depth,
    localPoint: plain3(local), worldPoint: plain3(world), cameraPoint: plain3(cameraPoint), ndc: plain3(ndc)};
}

/** Shared screen layout for the label background, text and leader. No implicit clamp. */
export function layoutLabel({point, size, offset = [0, 0], align = 'left', verticalAlign = 'top', bounds, constrain = false}) {
  const p = point2(point), delta = point2(offset);
  const width = size.width, height = size.height;
  if (![p.x, p.y, delta.x, delta.y, width, height].every(Number.isFinite) || width < 0 || height < 0) {
    throw new RangeError('Label geometry must be finite with nonnegative dimensions.');
  }
  if (!['left', 'center', 'right'].includes(align) || !['top', 'center', 'bottom'].includes(verticalAlign)) {
    throw new TypeError('Invalid label alignment.');
  }
  let x = p.x + delta.x - (align === 'center' ? width / 2 : align === 'right' ? width : 0);
  let y = p.y + delta.y - (verticalAlign === 'center' ? height / 2 : verticalAlign === 'bottom' ? height : 0);
  if (bounds && constrain) {
    x = Math.max(bounds.x, Math.min(x, bounds.x + Math.max(0, bounds.width - width)));
    y = Math.max(bounds.y, Math.min(y, bounds.y + Math.max(0, bounds.height - height)));
  }
  const rectangle = {x, y, width, height};
  const to = {x: Math.max(x, Math.min(p.x, x + width)), y: Math.max(y, Math.min(p.y, y + height))};
  const inside = p.x >= x && p.x <= x + width && p.y >= y && p.y <= y + height;
  const outOfBounds = Boolean(bounds && (x < bounds.x || y < bounds.y || x + width > bounds.x + bounds.width || y + height > bounds.y + bounds.height));
  return {rectangle, leader: {from: p, to, visible: !inside}, outOfBounds};
}

function svgElement(document, tag, attributes = {}) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, String(value));
  return node;
}

function setAttributes(node, attributes) {
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, String(value));
}

/** Crisp, unrotated SVG screen labels. Call update AFTER this frame's object/camera changes.
 * width/height are fallback CSS stage sizes for non-layout environments, never render-buffer sizes.
 */
export function createScreenLabels({camera, canvas, container, stage, width, height, viewport,
  fontFamily = 'CodeVideo', fontSize = 24, fontWeight = 500, padding = 9,
  color = '#f8fafc', background = '#142033', backgroundOpacity = 0.92,
  lineColor = '#b7ccdd', lineWidth = 1.5, borderRadius = 6} = {}) {
  container ??= stage ?? canvas?.parentElement;
  if (!container?.ownerDocument || !canvas) throw new TypeError('A canvas and overlay container are required.');
  const document = container.ownerDocument;
  const previousPosition = container.style.position;
  const computedPosition = document.defaultView?.getComputedStyle?.(container).position;
  const changedPosition = (!computedPosition || computedPosition === 'static') && (!previousPosition || previousPosition === 'static');
  if (changedPosition) container.style.position = 'relative';
  const svg = svgElement(document, 'svg', {'aria-hidden': 'true', 'data-code-video-screen-labels': ''});
  Object.assign(svg.style, {position: 'absolute', left: '0', top: '0', width: '100%', height: '100%',
    overflow: 'visible', pointerEvents: 'none', zIndex: '10'});
  svg.setAttribute('preserveAspectRatio', 'none');
  container.appendChild(svg);
  const items = new Map();
  let disposed = false;
  let lastStage = null, lastViewport = null;
  const ready = Promise.resolve(document.fonts?.ready).then(() => {
    for (const item of items.values()) item.measuredText = null;
  });

  function geometry() {
    const containerRect = container.getBoundingClientRect();
    const canvasRect = canvas.getBoundingClientRect();
    const stageWidth = container.clientWidth || width || canvas.clientWidth || canvasRect.width;
    const stageHeight = container.clientHeight || height || canvas.clientHeight || canvasRect.height;
    validViewport({width: stageWidth, height: stageHeight});
    // DOM rects include an ancestor CSS transform; normalize back into the stage's CSS pixels.
    const scaleX = container.offsetWidth ? containerRect.width / container.offsetWidth : 1;
    const scaleY = container.offsetHeight ? containerRect.height / container.offsetHeight : 1;
    const requested = typeof viewport === 'function' ? viewport() : viewport;
    const view = requested ? validViewport(requested) : validViewport({
      x: (canvasRect.left - containerRect.left) / (scaleX || 1) - (container.clientLeft || 0) + (container.scrollLeft || 0),
      y: (canvasRect.top - containerRect.top) / (scaleY || 1) - (container.clientTop || 0) + (container.scrollTop || 0),
      width: canvasRect.width / (scaleX || 1), height: canvasRect.height / (scaleY || 1),
    });
    return {stage: {x: 0, y: 0, width: stageWidth, height: stageHeight}, viewport: view};
  }

  function add(mode, options) {
    if (disposed) throw new Error('Screen labels have been disposed.');
    const id = options.id;
    if (typeof id !== 'string' || !id || items.has(id)) throw new Error('Each label needs a unique nonempty string id.');
    const group = svgElement(document, 'g', {'data-label-id': id});
    const line = svgElement(document, 'line', {stroke: options.lineColor ?? lineColor, 'stroke-width': options.lineWidth ?? lineWidth,
      'stroke-linecap': 'round', 'vector-effect': 'non-scaling-stroke'});
    const dot = svgElement(document, 'circle', {r: options.dotRadius ?? 2.5, fill: options.lineColor ?? lineColor});
    const rect = svgElement(document, 'rect', {fill: options.background ?? background, 'fill-opacity': options.backgroundOpacity ?? backgroundOpacity,
      rx: options.borderRadius ?? borderRadius});
    const text = svgElement(document, 'text', {fill: options.color ?? color, 'font-family': options.fontFamily ?? fontFamily,
      'font-size': options.fontSize ?? fontSize, 'font-weight': options.fontWeight ?? fontWeight});
    for (const child of [line, dot, rect, text]) group.appendChild(child);
    svg.appendChild(group);
    const item = {mode, options: {...options}, group, line, dot, rect, text, measuredText: null, measured: null, spans: [], state: null};
    items.set(id, item);
    return id;
  }

  function measure(item, value) {
    if (item.measuredText === value) return item.measured;
    while (item.text.firstChild) item.text.removeChild(item.text.firstChild);
    const size = item.options.fontSize ?? fontSize;
    const leading = item.options.lineHeight ?? size * 1.28;
    item.spans = value.split('\n').map((line, index) => {
      const span = svgElement(document, 'tspan', {x: 0, y: index * leading});
      span.textContent = line || '\u00a0';
      item.text.appendChild(span);
      return span;
    });
    const bbox = item.text.getBBox();
    if (![bbox.x, bbox.y, bbox.width, bbox.height].every(Number.isFinite)) throw new Error(`Cannot measure label ${item.options.id}.`);
    item.measuredText = value;
    item.measured = {x: bbox.x, y: bbox.y, width: bbox.width, height: bbox.height, leading};
    return item.measured;
  }

  function diagnostics() {
    // Plain JSON-ready copies; no live Vector3, DOM element, or mutable Object3D references.
    return JSON.parse(JSON.stringify({stage: lastStage, viewport: lastViewport,
      labels: [...items.values()].map(item => item.state ?? {id: item.options.id, mode: item.mode, visible: false, reason: 'not-updated'})}));
  }

  return {
    element: svg,
    ready,
    addWorld(options) { return add('world', options); },
    addHud(options) { return add('hud', options); },
    setText(id, text) {
      const item = items.get(id); if (!item) throw new Error(`Unknown label: ${id}`);
      item.options.text = text;
    },
    setViewport(value) { viewport = value; },
    remove(id) { const item = items.get(id); if (item) { item.group.remove(); items.delete(id); } },
    update() {
      if (disposed) throw new Error('Screen labels have been disposed.');
      const measuredGeometry = geometry();
      lastStage = measuredGeometry.stage; lastViewport = measuredGeometry.viewport;
      setAttributes(svg, {viewBox: `0 0 ${lastStage.width} ${lastStage.height}`});
      refreshCamera(camera);
      for (const item of items.values()) {
        const o = item.options;
        const value = String((typeof o.text === 'function' ? o.text() : o.text) ?? '');
        const projection = item.mode === 'world' ? projectAnchor({object: o.object, anchor: o.anchor, camera, viewport: lastViewport})
          : {...point2(typeof o.position === 'function' ? o.position() : o.position), visible: true, reason: 'visible'};
        const visible = projection.visible && value.length > 0;
        item.state = {id: o.id, mode: item.mode, visible, reason: value.length ? projection.reason : 'empty-text',
          projectedAnchor: {x: projection.x, y: projection.y}, worldPoint: projection.worldPoint ?? null,
          cameraPoint: projection.cameraPoint ?? null, ndc: projection.ndc ?? null, depth: projection.depth ?? null,
          labelBox: null, leader: null, labelOutOfBounds: false};
        if (!visible) { item.group.setAttribute('display', 'none'); continue; }
        // Restore before measuring: display:none SVG elements may report empty boxes.
        item.group.removeAttribute('display');
        const measured = measure(item, value);
        const inset = o.padding ?? padding;
        const padX = typeof inset === 'number' ? inset : inset.x;
        const padY = typeof inset === 'number' ? inset : inset.y;
        const layout = layoutLabel({point: projection, size: {width: measured.width + padX * 2, height: measured.height + padY * 2},
          offset: o.offset ?? (item.mode === 'world' ? [18, -18] : [0, 0]), align: o.align ?? 'left',
          verticalAlign: o.verticalAlign ?? (item.mode === 'world' ? 'bottom' : 'top'), bounds: lastStage, constrain: o.constrain === true});
        setAttributes(item.rect, layout.rectangle);
        const textX = layout.rectangle.x + padX - measured.x, textY = layout.rectangle.y + padY - measured.y;
        item.spans.forEach((span, index) => setAttributes(span, {x: textX, y: textY + index * measured.leading}));
        const showLeader = item.mode === 'world' && o.leader !== false && layout.leader.visible;
        setAttributes(item.line, {x1: projection.x, y1: projection.y, x2: layout.leader.to.x, y2: layout.leader.to.y,
          visibility: showLeader ? 'visible' : 'hidden'});
        setAttributes(item.dot, {cx: projection.x, cy: projection.y, visibility: showLeader ? 'visible' : 'hidden'});
        Object.assign(item.state, {labelBox: layout.rectangle, leader: {...layout.leader, visible: showLeader}, labelOutOfBounds: layout.outOfBounds});
      }
      return diagnostics();
    },
    diagnostics,
    dispose() {
      svg.remove(); items.clear(); disposed = true;
      if (changedPosition && container.style.position === 'relative') container.style.position = previousPosition;
    },
  };
}

function boxCorners(box) {
  const corners = [];
  for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) corners.push(new Vector3(x, y, z));
  return corners;
}

/** Fit an object's world AABB, retaining camera orientation and object transforms.
 * Padding is in viewport CSS pixels. Larger top padding reserves a title region.
 * If using controls, assign result.target to controls.target to retain this framing.
 */
export function fitCameraToObject(camera, object, {viewport, padding = 32, updateClipping = true} = {}) {
  const view = validViewport(viewport);
  const insets = typeof padding === 'number' ? {top: padding, right: padding, bottom: padding, left: padding}
    : {top: 0, right: 0, bottom: 0, left: 0, ...padding};
  if (!Object.values(insets).every(value => Number.isFinite(value) && value >= 0) || insets.left + insets.right >= view.width || insets.top + insets.bottom >= view.height) {
    throw new RangeError('Camera padding must leave a positive viewport area.');
  }
  if (!camera.isPerspectiveCamera && !camera.isOrthographicCamera) throw new TypeError('Fit supports perspective and orthographic cameras.');
  object.updateWorldMatrix(true, true);
  const box = new Box3().setFromObject(object, true);
  if (box.isEmpty() || ![...box.min, ...box.max].every(Number.isFinite)) throw new Error('Cannot fit an empty or non-finite object.');
  if (camera.isPerspectiveCamera) camera.aspect = view.width / view.height;
  refreshCamera(camera);
  const cameraScale = camera.getWorldScale(new Vector3());
  if ([...cameraScale].some(value => Math.abs(value - 1) > 1e-6)) {
    throw new RangeError('Camera fitting requires an unscaled camera rig. Anchor projection supports transformed rigs.');
  }
  const orientation = camera.getWorldQuaternion(new Quaternion());
  const right = new Vector3(1, 0, 0).applyQuaternion(orientation);
  const up = new Vector3(0, 1, 0).applyQuaternion(orientation);
  const back = new Vector3(0, 0, 1).applyQuaternion(orientation);
  const center = box.getCenter(new Vector3());
  const corners = boxCorners(box).map(p => p.sub(center)).map(p => ({x: p.dot(right), y: p.dot(up), z: p.dot(back)}));
  const leftNdc = -1 + 2 * insets.left / view.width, rightNdc = 1 - 2 * insets.right / view.width;
  const bottomNdc = -1 + 2 * insets.bottom / view.height, topNdc = 1 - 2 * insets.top / view.height;
  const centerX = (leftNdc + rightNdc) / 2, centerY = (bottomNdc + topNdc) / 2;
  let distance, shiftX, shiftY;
  if (camera.isPerspectiveCamera) {
    const m = camera.projectionMatrix.elements;
    distance = Math.max(0.001, ...corners.map(p => p.z + Math.max(camera.near * 1.01, 0.001)));
    for (const p of corners) {
      distance = Math.max(distance,
        (m[0] * p.x + (rightNdc + m[8]) * p.z) / (rightNdc - centerX),
        (-m[0] * p.x - (leftNdc + m[8]) * p.z) / (centerX - leftNdc),
        (m[5] * p.y + (topNdc + m[9]) * p.z) / (topNdc - centerY),
        (-m[5] * p.y - (bottomNdc + m[9]) * p.z) / (centerY - bottomNdc));
    }
    distance *= 1.0001;
    shiftX = -(centerX + m[8]) * distance / m[0];
    shiftY = -(centerY + m[9]) * distance / m[5];
  } else {
    const spanX = Math.max(...corners.map(p => p.x)) - Math.min(...corners.map(p => p.x));
    const spanY = Math.max(...corners.map(p => p.y)) - Math.min(...corners.map(p => p.y));
    const projection = camera.projectionMatrix.elements;
    const xPerZoom = projection[0] / camera.zoom, yPerZoom = projection[5] / camera.zoom;
    camera.zoom = Math.min((rightNdc - leftNdc) / (xPerZoom * Math.max(spanX, 1e-8)),
      (topNdc - bottomNdc) / (yPerZoom * Math.max(spanY, 1e-8))) / 1.0001;
    camera.updateProjectionMatrix();
    const m = camera.projectionMatrix.elements;
    shiftX = (m[12] - centerX) / m[0]; shiftY = (m[13] - centerY) / m[5];
    distance = Math.max(camera.getWorldPosition(new Vector3()).sub(center).dot(back), ...corners.map(p => p.z + Math.max(camera.near, 0.001) + 1));
  }
  const target = center.clone().addScaledVector(right, shiftX).addScaledVector(up, shiftY);
  const position = target.clone().addScaledVector(back, distance);
  camera.position.copy(camera.parent ? camera.parent.worldToLocal(position.clone()) : position);
  if (updateClipping) {
    const minDepth = Math.min(...corners.map(p => distance - p.z)), maxDepth = Math.max(...corners.map(p => distance - p.z));
    camera.near = Math.min(camera.near, Math.max(0.001, minDepth * 0.5));
    camera.far = Math.max(camera.far, maxDepth * 1.1, camera.near + 1);
  }
  refreshCamera(camera);
  return {center, target, position, distance, zoom: camera.zoom, bounds: box, viewport: view, padding: insets};
}
