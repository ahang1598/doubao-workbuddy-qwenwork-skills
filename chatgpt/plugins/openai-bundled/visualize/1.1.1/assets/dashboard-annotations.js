(() => {
  const blocks = "dash-block, experimental-dash-block, [data-dashboard-block]";
  const plots = "[data-viz-container],viz-chart";
  const marker = "[data-annotate]";
  const filters = [
    ".filters :is(select,input,button)[id]",
    ":is(.dashboard-dropdown,.field,label) select.form-select[id]",
    ":is(dash-filters,dash-date-range,experimental-dash-date-range)[id]",
  ].join(",");
  // Labels with their own durable content keys keep existing threads.
  const filterFields = `:is(.dashboard-dropdown,.field,label):not(label[id],label[for]):has(> :is(${filters}))`;
  const hovered = "data-codex-dashboard-annotation-hover";
  const tool = "__codex_visualization_annotations__";

  let mode = window.openai?.sandboxDocumentState;
  let listeners;
  let surface;
  let drag;
  let pressed;
  let highlight;
  let anchor;
  let comments;
  let lastClick;

  function identifier(value) {
    return typeof value === "string" &&
      value &&
      value.trim() === value &&
      value.length <= 160
      ? value
      : null;
  }

  const content = "h1,h2,h3,h4,h5,h6,p,label,output,span,caption,figcaption,li";
  const selectors = {
    block: blocks,
    text: [marker, filters, filterFields].join(","),
    tab: '[role="tab"]',
    table: "table",
    row: "tr",
    cell: "th,td",
    content: content + "," + plots,
  };
  const candidates = Object.values(selectors).join(",");
  let indexes = new WeakMap();

  function textOf(element) {
    // visibility:hidden suppresses innerText without removing the target.
    const text = element.innerText ||
      (getComputedStyle(element).visibility !== "visible" ? element.textContent : "");
    return (text ?? "").replace(/\s+/g, " ").trim();
  }

  function semanticTarget(kind, parts, label) {
    // Keys carry authored identities. An ambiguous or oversized key falls back
    // to a meaningful ancestor rather than selecting by DOM position.
    const id = JSON.stringify(parts);
    return identifier(id) && label
      ? { kind, id, label: displayLabel(label, id) }
      : null;
  }

  function tabTarget(element, requireIds = false) {
    const list = element.closest('[role="tablist"]');
    if (!list) return null;
    const component = list.closest("experimental-dash-tabs,dash-tabs");
    const listId = component?.id || list.id;
    const attr = ["value", "aria-controls", "id"].find((name) =>
      element.getAttribute(name),
    );
    if (requireIds && (!identifier(listId) || !attr)) return null;
    const listName = listId || list.getAttribute("aria-label");
    const label = textOf(element) || element.getAttribute("aria-label");
    const value = attr ? element.getAttribute(attr) : label;
    // Legacy two-part keys could be labels. Never reinterpret one as an ID.
    return value && semanticTarget(
      "tab", [listName ?? "tabs", attr ?? "label", value], label || value,
    );
  }

  function contentTarget(element) {
    const label = textOf(element) || element.getAttribute("aria-label");
    if (
      !label ||
      (element.matches("span") && element.querySelector(candidates))
    )
      return null;
    const tag = element.localName;
    const section = element.closest(
      'section[id],article[id],figure[id],[role="tabpanel"][id]',
    );
    const scope = section ? [section.id] : [];
    if (element.id)
      return semanticTarget("content", [tag, "id", element.id], label);
    if (element.matches("label[for]"))
      return semanticTarget("content", [tag, "for", element.htmlFor], label);
    if (tag === "output")
      return semanticTarget("content", [...scope, tag], label);
    return semanticTarget(
      "content",
      [...scope, tag, label.slice(0, 88)],
      label,
    );
  }

  // A single labeled control owns the whole field. In a group each
  // control stays independently selectable.
  function filterControl(element) {
    const field = element.closest(filterFields);
    if (!field) return element;
    const controls = field.querySelectorAll(filters);
    if (controls.length === 1) return element === field ? controls[0] : null;
    return element === field ? null : element;
  }

  function filterLabel(control, field) {
    const label = control.getAttribute("aria-label");
    if (label) return label;
    if (control.matches("button")) return textOf(control);
    const caption = control.labels?.[0] ?? field;
    if (caption === control) return control.id;
    // Exclude the select's options from the shared comment.
    return Array.from(caption.childNodes, (node) => {
      if (node instanceof Text) return node.data;
      if (node instanceof HTMLElement && !node.contains(control) && node.checkVisibility())
        return node.innerText;
      return "";
    }).join(" ");
  }

  // Match DashboardPage.connect's filter keys even on saved Pages that
  // subscribe directly or add controls after connecting.
  function filterTarget(element) {
    const control = filterControl(element);
    if (!identifier(control?.id) || control.closest(marker)) return null;
    const id = identifier("filter-" + control.id);
    if (!id) return null;
    return {
      kind: "text",
      id,
      label: displayLabel(filterLabel(control, element), control.id),
    };
  }

  function isChart(element) {
    return element.localName === "viz-chart" || element.localName.startsWith("viz-chart-");
  }

  function plotTarget(plot) {
    const attr = identifier(plot.getAttribute("data-annotate")) ? "data-annotate" : "id";
    const id = identifier(plot.getAttribute(attr));
    if (!id) return null;
    // A comparison can draw several charts inside a single shadow root.
    const hosts = isChart(plot) ? [plot] : Array.from(plot.children).filter(isChart);
    if (hosts.length > 1) return null;
    // A new chart ID or a comparison replaces the shadow children even
    // when the same container and chart element stay mounted.
    const root = hosts[0]?.shadowRoot;
    if (root) comments?.changes.observe(root, { childList: true });
    const key = ["chart", attr, id];
    let title;
    if (hosts.length) {
      try {
        const config = hosts[0].config;
        if (config?.charts) return null;
        const chartId = config?.id;
        if (chartId != null) {
          if (!identifier(chartId)) return null;
          key.push(chartId);
        }
        if (typeof config?.title === "string") title = config.title;
      } catch {
        return null;
      }
    }
    const label = plot.getAttribute("aria-label") || title || id;
    return semanticTarget("content", key, label);
  }

  function authored(element) {
    if (!(element instanceof HTMLElement)) return false;
    if (
      element.closest(
        'svg,canvas,[data-codex-dashboard-review-overlay],[data-viz-container] *,.recharts-wrapper,[slot="viz-block-info"],[slot="viz-block-source"],[slot="layout-controls"]',
      )
    )
      return false;
    for (let ancestor = element; ancestor; ancestor = ancestor.parentElement) {
      if (isChart(ancestor) && !(ancestor === element && element.matches(plots)))
        return false;
    }
    return true;
  }

  function describe(element) {
    if (!authored(element)) return null;
    const block = element.closest(blocks);
    if (
      block &&
      (!identifier(block.id) || document.getElementById(block.id) !== block)
    )
      return null;
    let target;
    if (element === block) {
      const label =
        block.getAttribute("heading") ||
        block.getAttribute("aria-label") ||
        block.querySelector("h1,h2,h3,h4,h5,h6")?.innerText ||
        block.id;
      return {
        kind: "block",
        id: block.id,
        label: displayLabel(label, block.id),
      };
    }
    const marked = identifier(element.getAttribute("data-annotate"));
    if (element.matches(plots)) {
      target = plotTarget(element);
    } else if (marked) {
      target = {
        kind: "text",
        id: marked,
        label: displayLabel(
          element.getAttribute("aria-label") || element.innerText,
          marked,
        ),
      };
    } else if (element.matches(selectors.tab)) {
      target = tabTarget(element);
    } else if (element.matches("table,tr,th,td")) {
      target = tableTarget(element);
    } else if (element.matches(filters) || element.matches(filterFields)) {
      target = filterTarget(element);
    } else if (
      element.matches(content) &&
      !element.closest('button,[role="tab"],[contenteditable="true"]')
    ) {
      target = contentTarget(element);
    }
    return target && { ...target, ...(block && { blockId: block.id }) };
  }

  function locate(key) {
    if (!key || !Object.hasOwn(selectors, key.kind) || !identifier(key.id))
      return null;
    if (key.kind === "block") {
      const found = document.querySelectorAll("#" + CSS.escape(key.id));
      return found.length === 1 && found[0].matches(blocks) ? found[0] : null;
    }
    const scope = key.blockId
      ? locate({ kind: "block", id: key.blockId })
      : document;
    if (!scope || (key.blockId && !scope.matches(blocks))) return null;
    let kinds = indexes.get(scope);
    if (!kinds) indexes.set(scope, (kinds = new Map()));
    if (!kinds.has(key.kind)) {
      const index = new Map();
      for (const candidate of scope.querySelectorAll(selectors[key.kind])) {
        if (candidate.closest(blocks) !== (scope === document ? null : scope))
          continue;
        const target = describe(candidate);
        if (target?.kind === key.kind) {
          index.set(target.id, index.has(target.id) ? null : candidate);
        }
      }
      kinds.set(key.kind, index);
    }
    const found = kinds.get(key.kind).get(key.id);
    if (found && (key.kind === "row" || key.kind === "cell")) {
      const table = found.closest("table");
      if (locate(describe(table)) !== table) return null;
      const row = found.closest("tr");
      const rowTarget = row && describe(row);
      if (key.kind === "cell" && rowTarget && locate(rowTarget) !== row)
        return null;
    }
    return found ?? null;
  }

  // A reused heading or value can match a different element after an edit.
  // Keep text-based matches for temporary notes only.
  function locateComment(key) {
    const element = locate(key);
    if (!element) return null;
    switch (key.kind) {
      case "content":
        if (element.id || element.matches(plots)) break;
        if (element.matches("label") && element.htmlFor) break;
        return null;
      case "tab":
        if (!tabTarget(element, true)) return null;
        break;
      case "table":
      case "row":
      case "cell":
        if (!tableTarget(element, true)) return null;
        break;
    }
    return element;
  }

  function unique(element) {
    const target = element && describe(element);
    const resolve = mode?.dashboardCommentMode ? locateComment : locate;
    return target && resolve(target) === element ? element : null;
  }

  function selectedTarget(element) {
    const target = describe(element);
    if (!target) return null;
    const declared =
      element.getAttribute("sources") ||
      element.closest(blocks)?.getAttribute("sources");
    const sources = declared
      ?.trim()
      .split(/\s+/)
      .filter((name) => name && name.length <= 120)
      .slice(0, 8);
    return sources?.length
      ? { ...target, sources: [...new Set(sources)] }
      : target;
  }

  function pick(element) {
    if (!(element instanceof Element)) return null;
    const block = element.closest(blocks);
    // Only temporary requests may fall back to a wrapper spanning several plots.
    const plot = element.closest("[data-viz-container]") ?? element.closest("viz-chart");
    if (plot && unique(plot)) return plot;
    if (mode?.dashboardCommentMode && (plot || isChart(element))) return null;
    const marked = element.closest(marker) ?? element.closest(filterFields);
    if (marked?.closest(blocks) === block && unique(marked)) return marked;
    const tab = element.closest(selectors.tab);
    if (tab && unique(tab)) return tab;
    // A formatted number inside a cell belongs to its row and column. Keep
    // headings, captions and authored text selectable elsewhere in the document.
    const cell = element.closest("th,td");
    const start = cell ?? element;
    for (let current = start; current; current = current.parentElement) {
      if (current.matches(candidates) && unique(current)) return current;
      if (current === block) break;
    }
    return null;
  }

  // The caller walks ancestors from the hit and verifies the key is unique
  // within its block. An unidentifiable cell can therefore select its row/table.
  function tableTarget(element, requireIds = false) {
    if (!element.matches("table, tr, th, td")) return null;
    const table = element.closest("table");
    if (!table || (requireIds && !table.id)) return null;
    const section = table.closest("section[id], article[id], figure[id]");
    const caption =
      table.getAttribute("aria-label")?.trim() ||
      (table.caption && textOf(table.caption));
    const heading = section?.querySelector(
      ":scope > :is(h1,h2,h3,h4,h5,h6,figcaption)",
    );
    const title =
      caption || (heading && textOf(heading)) || table.id || "Table";
    const tableKey = table.id
      ? ["id", table.id]
      : caption
        ? ["name", caption]
        : section
          ? ["section", section.id]
          : ["table"];
    if (element === table) return semanticTarget("table", tableKey, title);

    const row = element.closest("tr");
    if (!row || row.closest("table") !== table) return null;
    const headerRow =
      table.tHead?.rows.length === 1
        ? table.tHead.rows[0]
        : !table.tHead &&
            Array.from(table.rows[0]?.cells ?? []).every((cell) =>
              cell.matches("th:not([scope=row])"),
            )
          ? table.rows[0]
          : null;
    function columnKey(cell) {
      if (requireIds && !cell.id) return null;
      const name = textOf(cell);
      return cell.id ? ["id", cell.id] : name ? ["name", name] : null;
    }
    if (
      element.matches("th") &&
      (row === headerRow ||
        element.scope === "col" ||
        (row.parentElement === table.tHead && element.scope !== "row"))
    ) {
      const key = columnKey(element);
      return (
        key &&
        semanticTarget(
          "cell",
          [...tableKey, "column", ...key],
          `${title} · ${textOf(element) || element.id}`,
        )
      );
    }
    if (row === headerRow || row.parentElement === table.tHead) return null;

    if (requireIds && !row.id) return null;
    const first = row.cells[0];
    const header =
      Array.from(row.cells).find((cell) => cell.matches("th[scope=row]")) ||
      (first?.matches("th:not([scope=col])") ? first : null);
    const firstText = first && textOf(first);
    // Plain generated tables conventionally put a dimension or date first.
    // A measurement alone is too volatile to identify its row across refreshes.
    const dimension =
      firstText &&
      (/^\p{L}/u.test(firstText) || /^\d{4}-\d{2}-\d{2}\b/.test(firstText))
        ? firstText
        : null;
    const rowName =
      row.getAttribute("aria-label")?.trim() ||
      (header && textOf(header)) ||
      dimension ||
      row.id;
    const rowKey = row.id ? ["id", row.id] : rowName ? ["name", rowName] : null;
    if (!rowKey) return null;
    const rowParts = [...tableKey, "row", ...rowKey];
    if (element === row)
      return semanticTarget("row", rowParts, `${title} · ${rowName}`);

    // Positional matching is only meaningful for a simple rectangular table.
    // The *stored* key is the column heading, so moving the column is safe.
    const column = headerRow?.cells[element.cellIndex];
    const rectangular =
      column &&
      headerRow.cells.length === row.cells.length &&
      [...headerRow.cells, ...row.cells].every(
        (cell) => cell.colSpan === 1 && cell.rowSpan === 1,
      );
    const columnName = rectangular && textOf(column);
    const cellKey = element.id
      ? ["id", element.id]
      : rectangular && columnKey(column);
    if (!cellKey) return null;
    return semanticTarget(
      "cell",
      [...rowParts, "cell", ...cellKey],
      [title, rowName, columnName || element.id, textOf(element)]
        .filter(Boolean)
        .join(" · "),
    );
  }

  function displayLabel(value, fallback) {
    return value?.replace(/\s+/g, " ").trim().slice(0, 240) || fallback;
  }

  function mark(element) {
    if (element === highlight) return;
    highlight?.removeAttribute(hovered);
    highlight = element;
    highlight?.setAttribute(hovered, "");
    syncOverlays();
  }

  function report(target, rect, tracking = false, additional = false, point) {
    void window.openai
      .callTool(tool, {
        type: "dashboard-select",
        target,
        rect,
        ...(point && { point }),
        ...(tracking && { tracking: true }),
        ...(additional && { additional: true }),
      })
      .catch(() => {});
  }

  function select(element, additional, pointer) {
    const target = selectedTarget(element);
    if (!target) return;
    const { x, y, width, height } = element.getBoundingClientRect();
    if (!width || !height) return;
    const relative = pointer && {
      x: Math.max(0, Math.min(1, (pointer.clientX - x) / width)),
      y: Math.max(0, Math.min(1, (pointer.clientY - y) / height)),
    };
    lastClick = { target, relative };
    if (sameTarget(anchor?.key, target)) anchor.relative = relative;
    const rect = { x, y, width, height };
    report(target, rect, false, additional, pointInRect(rect, relative));
  }

  function pointInRect(rect, relative) {
    return relative && {
      x: rect.x + relative.x * rect.width,
      y: rect.y + relative.y * rect.height,
    };
  }

  function sameTarget(a, b) {
    return a?.kind === b?.kind && a?.id === b?.id && a?.blockId === b?.blockId;
  }

  function track(key) {
    if (sameTarget(anchor?.key, key)) return;
    if (key == null && anchor) lastClick = undefined;
    anchor?.stop();
    anchor = undefined;
    if (!key || !identifier(key.id)) return;
    const controller = new AbortController();
    const resize = new ResizeObserver(schedule);
    let element;
    let target;
    let frame;
    let previous;
    let dirty = true;
    function schedule() {
      if (frame == null) frame = requestAnimationFrame(measure);
    }
    function measure() {
      frame = undefined;
      if (dirty || !element?.isConnected) {
        dirty = false;
        const next = locate(key);
        if (next !== element) {
          resize.disconnect();
          element = next;
          if (element) resize.observe(element);
        }
        if (!element) {
          previous = undefined;
          return;
        }
        target = selectedTarget(element);
      }
      let { x, y, width, height } = element.getBoundingClientRect();
      if (!width || !height || !innerWidth || !innerHeight) return;
      if (
        x + width <= 0 ||
        y + height <= 0 ||
        x >= innerWidth ||
        y >= innerHeight
      ) {
        x = Math.max(0, Math.min(innerWidth - 1, x + width / 2));
        y = Math.max(0, Math.min(innerHeight - 1, y + height / 2));
        width = height = 1;
      }
      const rect = { x, y, width, height };
      if (
        previous &&
        Object.keys(rect).every((name) => rect[name] === previous[name])
      )
        return;
      previous = rect;
      report(target, rect, true, false, pointInRect(rect, anchor.relative));
    }
    const options = { signal: controller.signal, capture: true };
    window.addEventListener("scroll", schedule, options);
    window.addEventListener("resize", schedule, options);
    anchor = {
      key,
      relative: sameTarget(lastClick?.target, key) ? lastClick.relative : undefined,
      rebind(records) {
        const scope = element?.closest(blocks);
        if (
          !scope ||
          !element?.isConnected ||
          records.some(
            ({ target }) => scope.contains(target) || target.contains(scope),
          )
        ) {
          dirty = true;
          schedule();
        }
      },
      stop() {
        controller.abort();
        resize.disconnect();
        if (frame != null) cancelAnimationFrame(frame);
      },
    };
    schedule();
  }

  // Reuse each ancestor's visible bounds across markers in a single measurement.
  function commentClip(element, clips, position = getComputedStyle(element).position) {
    // Out-of-flow boxes escape overflow between the box and its containing block.
    const parent =
      position === "fixed" || position === "absolute"
        ? element.offsetParent
        : element.parentElement;
    if (!parent || parent === document.scrollingElement) {
      return { left: 0, top: 0, right: innerWidth, bottom: innerHeight };
    }
    if (clips.has(parent)) return clips.get(parent);
    const { display, overflowX, overflowY, position: parentPosition } = getComputedStyle(parent);
    const outer = commentClip(parent, clips, parentPosition);
    let clip = outer;
    if (
      (overflowX !== "visible" || overflowY !== "visible") &&
      display !== "contents" &&
      !(display === "inline" && parent instanceof HTMLElement)
    ) {
      const box = parent.getBoundingClientRect();
      // Overflow clips inside borders and scrollbars. Scale client bounds to the viewport.
      if (parent instanceof HTMLElement) {
        const scaleX = parent.offsetWidth ? box.width / parent.offsetWidth : 1;
        const scaleY = parent.offsetHeight ? box.height / parent.offsetHeight : 1;
        box.x += parent.clientLeft * scaleX;
        box.y += parent.clientTop * scaleY;
        box.width = parent.clientWidth * scaleX;
        box.height = parent.clientHeight * scaleY;
      }
      clip = {
        left: overflowX === "visible" ? outer.left : Math.max(outer.left, box.left),
        right: overflowX === "visible" ? outer.right : Math.min(outer.right, box.right),
        top: overflowY === "visible" ? outer.top : Math.max(outer.top, box.top),
        bottom: overflowY === "visible" ? outer.bottom : Math.min(outer.bottom, box.bottom),
      };
    }
    clips.set(parent, clip);
    return clip;
  }

  // Only DOM keys and a temporary index cross the sandbox boundary. Authors,
  // thread IDs, messages, and the interactive markers stay in the Page host.
  function trackComments(revision) {
    if (revision === comments?.revision) {
      // The host resends state when the frame is ready to accept positions.
      comments?.retry();
      return;
    }
    comments?.stop();
    comments = undefined;
    if (!revision || !mode.dashboardCommentAnchors?.length) return;

    const controller = new AbortController();
    const options = { signal: controller.signal, capture: true };
    const resize = new ResizeObserver(schedule);
    const changes = new MutationObserver(() => {
      indexes = new WeakMap();
      elements = undefined;
      schedule();
    });
    const movement = new Map();
    let elements;
    let frame;
    let previous;
    function schedule() {
      if (frame == null && !controller.signal.aborted) {
        frame = requestAnimationFrame(measure);
      }
    }
    // Watch the visible rectangle for movement even when nothing resizes
    // (transforms, late-loading siblings). Offscreen targets watch the viewport.
    function watchMovement(target, rect, box) {
      const epsilon = 1e-6;
      const ratio = box ? Math.min(1, Math.fround(
        ((box.right - box.left) * (box.bottom - box.top)) / (rect.width * rect.height),
      )) : 0;
      // A clipped target can grow or shrink into the root. Leave one pixel
      // of room and observe either side of its current intersection ratio.
      const pad = ratio < 1 ? 1 : 0;
      const margin = box ? [
        pad - Math.floor(box.top), pad + Math.ceil(box.right) - innerWidth,
        pad + Math.ceil(box.bottom) - innerHeight, pad - Math.floor(box.left),
      ] : [0, 0, 0, 0];
      const rootMargin = margin.map((value) => value + "px").join(" ");
      const current = movement.get(target);
      if (current?.rootMargin === rootMargin && current.thresholds.includes(ratio)) return;
      current?.disconnect();
      // Touching an edge already counts as intersecting at zero area. Observe
      // the first positive area too, whether the target moves or the clip grows.
      const threshold = ratio > 0 && ratio < 1
        ? [0, Math.max(0, ratio - epsilon), ratio, Math.min(1, ratio + epsilon)]
        : [0, Number.EPSILON, 1];
      const observer = new IntersectionObserver(([entry]) => {
        const next = entry.boundingClientRect;
        if (next.right !== rect.right || next.top !== rect.top ||
            entry.intersectionRatio !== ratio) schedule();
      }, { root: document, rootMargin, threshold });
      movement.set(target, observer);
      observer.observe(target);
    }
    function measure() {
      frame = undefined;
      if (!elements) {
        resize.disconnect();
        resize.observe(document.documentElement);
        elements = mode.dashboardCommentAnchors.map((targets) =>
          targets.map(locateComment).filter(Boolean),
        );
        const targets = new Set(elements.flat());
        for (const [element, observer] of movement) {
          if (targets.has(element)) continue;
          observer.disconnect();
          movement.delete(element);
        }
        for (const element of targets) resize.observe(element);
        syncOverlays();
      }
      const positions = [];
      const detached = [];
      const clips = new Map();
      elements.forEach((targets, index) => {
        // A hidden or offscreen element still anchors its thread.
        if (!targets.length) detached.push(index);
        for (const target of targets) {
          const rect = target.getBoundingClientRect();
          const clip = commentClip(target, clips);
          const box = {
            left: Math.max(rect.left, clip.left),
            right: Math.min(rect.right, clip.right),
            top: Math.max(rect.top, clip.top),
            bottom: Math.min(rect.bottom, clip.bottom),
          };
          const visible = box.left < box.right && box.top < box.bottom &&
            target.checkVisibility({ visibilityProperty: true, opacityProperty: true });
          watchMovement(target, rect, visible ? box : null);
          if (!visible) continue;
          positions.push({
            index,
            x: Math.round(box.right),
            y: Math.round(box.top),
          });
          break;
        }
      });
      const next = JSON.stringify([positions, detached]);
      if (previous === next) return;
      previous = next;
      const sentMode = mode;
      void window.openai.callTool(tool, {
        type: "dashboard-comment-positions", revision, positions,
        ...(detached.length && { detached }),
      }).catch(() => {
        if (controller.signal.aborted || previous !== next) return;
        previous = undefined;
        if (mode !== sentMode) schedule();
      });
    }
    changes.observe(document, {
      subtree: true, childList: true, characterData: true,
      attributes: true, attributeFilter: [
        "id", "hidden", "class", "style", "role", "value", "scope", "for", "aria-label", "aria-controls",
        "data-annotate", "data-dashboard-block", "data-viz-container", "config",
      ],
    });
    // Clipped targets may not cross an intersection threshold during motion.
    for (const event of [
      "scroll", "resize", "transitionend", "transitioncancel",
      "animationend", "animationcancel",
    ]) {
      window.addEventListener(event, schedule, options);
    }
    // Visit plots again even if picking a target populated the index.
    indexes = new WeakMap();
    comments = {
      changes,
      revision,
      retry() {
        if (previous === undefined) schedule();
      },
      stop() {
        controller.abort();
        for (const observer of movement.values()) observer.disconnect();
        resize.disconnect();
        changes.disconnect();
        if (frame != null) cancelAnimationFrame(frame);
        indexes = new WeakMap();
      },
    };
    schedule();
  }

  // Let the browser hover only the comment surface. Authored CSS, native
  // titles and controls inside shadow roots never get the pointer.
  function enablePointerTargets(signal) {
    surface = document.createElement("div");
    surface.setAttribute("data-codex-dashboard-review-surface", "");
    surface.setAttribute("aria-hidden", "true");
    surface.title = "";
    surface.popover = "manual";
    mountSurface();
    window.addEventListener("toggle", raiseForPopover, { capture: true, signal });
    document.documentElement.setAttribute(
      "data-codex-dashboard-commenting",
      "",
    );
    signal.addEventListener("abort", () => {
      surface.remove();
      surface = drag = pressed = undefined;
      document.documentElement.removeAttribute(
        "data-codex-dashboard-commenting",
      );
    });
    const options = { capture: true, signal };
    window.addEventListener(
      "pointermove",
      (event) => {
        if (event.target !== surface) return;
        event.stopImmediatePropagation();
        if (drag && surface.hasPointerCapture(event.pointerId)) {
          drag.move(event);
          return;
        }
        mark(pick(hit(event)));
      },
      options,
    );
    surface.addEventListener("pointerleave", () => mark(null), { signal });
    const scrolling = { passive: false, signal };
    surface.addEventListener("wheel", scrollUnderPointer, scrolling);
    let start, previous;
    surface.addEventListener(
      "touchstart",
      (event) => {
        start = previous = event.touches.length === 1 ? event.touches[0] : null;
      },
      { signal },
    );
    surface.addEventListener(
      "touchmove",
      (event) => {
        if (!start || event.touches.length !== 1) return;
        const current = event.touches[0];
        scrollUnderPointer(
          event,
          start,
          previous.clientX - current.clientX,
          previous.clientY - current.clientY,
        );
        previous = current;
      },
      scrolling,
    );
  }

  function raiseForPopover(event) {
    const popover = event.target;
    if (event.newState !== "open" || popover === surface ||
        !popover.matches(":popover-open:not([data-codex-dashboard-review-overlay])")) return;
    if (surface.matches(":popover-open")) surface.hidePopover();
    mountSurface();
    syncOverlays();
  }

  // A modal makes even top-layer popovers outside its subtree inert.
  function mountSurface() {
    const parent =
      document.activeElement?.closest("dialog:modal") ??
      // Without focus, the backdrop hit identifies the topmost dialog.
      document.elementFromPoint(0, 0)?.closest("dialog:modal") ??
      document.documentElement;
    if (surface.parentElement === parent && surface.matches(":popover-open")) return;
    parent.append(surface);
    surface.showPopover();
    // Recreate pins above the new surface during syncOverlays.
    for (const overlay of overlays.values()) overlay.remove();
  }

  function hit(event) {
    return document
      .elementsFromPoint(event.clientX, event.clientY)
      .find((element) => element !== surface);
  }

  // Scroll inside open components without exposing their internal nodes as
  // annotation targets. Follow the rendered tree back through slots and hosts.
  function* scrollAncestors(event) {
    let el = hit(event);
    while (el?.shadowRoot) {
      const root = el.shadowRoot;
      const child = root
        .elementsFromPoint(event.clientX, event.clientY)
        .find((node) => node.getRootNode() === root);
      if (!child) break;
      el = child;
    }
    while (el && el !== document.scrollingElement) {
      yield el;
      el = el.assignedSlot || el.parentElement || el.getRootNode().host;
    }
  }

  function scrollRange(el, horizontal) {
    const size = horizontal ? el.clientWidth : el.clientHeight;
    const extent = horizontal ? el.scrollWidth : el.scrollHeight;
    if (!size || extent <= size) return;
    const style = getComputedStyle(el);
    const overflow = horizontal ? style.overflowX : style.overflowY;
    if (!["auto", "scroll"].includes(overflow)) return;
    return { size, extent, style, axis: horizontal ? "scrollLeft" : "scrollTop" };
  }

  // Keep the pointer on the surface even while dragging a nested scrollbar.
  function scrollbarDrag(event) {
    for (const el of scrollAncestors(event)) {
      for (const horizontal of [true, false]) {
        const range = scrollRange(el, horizontal);
        if (!range || range.style.scrollbarWidth === "none") continue;
        const { axis, size, extent, style } = range;
        const rect = el.getBoundingClientRect();
        const x = event.clientX - rect.left;
        const y = event.clientY - rect.top;
        if (x < 0 || y < 0 || x >= rect.width || y >= rect.height) continue;
        const distance = horizontal
          ? el.clientTop + el.clientHeight - y
          : style.direction === "rtl"
            ? x - el.clientLeft
            : el.clientLeft + el.clientWidth - x;
        // Overlay scrollbars sit inside the content. Keep clicks there
        // selectable until the mouse actually drags along the track.
        if (distance > 12) continue;
        const coord = horizontal ? "clientX" : "clientY";
        const before = el[axis];
        return {
          scrolling: distance <= 0,
          move(current) {
            const delta = current[coord] - event[coord];
            if (!this.scrolling && Math.abs(delta) < 4) return;
            this.scrolling = true;
            el[axis] = before + (delta * extent) / size;
            mark(null);
          },
        };
      }
    }
  }

  // The document still scrolls natively. Let nested tables and panels
  // consume wheel and one-finger gestures while they have room to scroll.
  function scrollUnderPointer(
    event,
    origin = event,
    dx = event.deltaX,
    dy = event.deltaY,
  ) {
    if (event.ctrlKey || !event.cancelable) return;
    const horizontal = event.shiftKey || Math.abs(dx) > Math.abs(dy);
    const delta = horizontal ? dx || dy : dy;
    for (const el of scrollAncestors(origin)) {
      const range = scrollRange(el, horizontal);
      if (!range) continue;
      const { axis, size, style } = range;
      const unit =
        event.deltaMode === WheelEvent.DOM_DELTA_PAGE
          ? size
          : event.deltaMode === WheelEvent.DOM_DELTA_LINE
            ? parseFloat(style.fontSize)
            : 1;
      const before = el[axis];
      el[axis] += delta * unit;
      if (el[axis] !== before) {
        event.preventDefault();
        mark(null);
        return;
      }
    }
  }

  function intercept(event) {
    if (!event.isTrusted || event.button !== 0) return;
    if (event.target !== surface) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (event.type === "pointerdown") {
      pressed = hit(event);
      drag = event.pointerType === "mouse" ? scrollbarDrag(event) : undefined;
      if (drag) surface.setPointerCapture(event.pointerId);
    }
    if (event.type !== "click") return;
    // Light-dismiss on pointerup can expose unrelated content before click.
    const target = hit(event);
    const changed = pressed && pressed !== target;
    const scrolled = drag?.scrolling;
    drag = pressed = undefined;
    if (scrolled || changed) return;
    const element = pick(target);
    if (element) select(element, event.shiftKey, event);
  }

  function enableKeyboardTargets(signal) {
    // In a popover or dialog, a chart keeps its tooltip inside its shadow
    // root. The document rule cannot hide a keyboard preview there.
    const hiddenTips = new CSSStyleSheet();
    hiddenTips.replaceSync(
      "[role=tooltip], [data-visualize-tooltip-root] { display: none !important }",
    );
    const roots = new Set();
    function watch(root) {
      if (!root || roots.has(root)) return;
      roots.add(root);
      root.addEventListener("toggle", raiseForPopover, { capture: true, signal });
      root.adoptedStyleSheets.push(hiddenTips);
    }
    function hideFocusedTips() {
      let root = document.activeElement?.shadowRoot;
      while (root) {
        watch(root);
        root = root.activeElement?.shadowRoot;
      }
    }
    hideFocusedTips();
    window.addEventListener("focusin", hideFocusedTips, { signal, capture: true });

    const originalTabIndex = new Map();
    function update(element) {
      watch(element.shadowRoot);
      if (element.matches(candidates) && describe(element)) {
        if (element.tabIndex < 0 && !originalTabIndex.has(element)) {
          originalTabIndex.set(element, element.getAttribute("tabindex"));
          element.setAttribute("tabindex", "0");
        }
      } else {
        restore(element);
      }
    }
    function restore(element) {
      if (
        originalTabIndex.has(element) &&
        element.getAttribute("tabindex") === "0"
      ) {
        const original = originalTabIndex.get(element);
        if (original == null) element.removeAttribute("tabindex");
        else element.setAttribute("tabindex", original);
      }
      originalTabIndex.delete(element);
    }
    function scan(node) {
      if (!(node instanceof Element)) return;
      update(node);
      node.querySelectorAll("*").forEach(update);
    }
    scan(document.documentElement);
    const observer = new MutationObserver((mutations) => {
      const records = mutations.filter((record) => {
        if (
          record.target.parentElement?.closest(
            "[data-codex-dashboard-review-overlay]",
          )
        )
          return false;
        if (
          record.target instanceof Element &&
          record.target.closest("[data-codex-dashboard-review-overlay]")
        )
          return false;
        return (
          record.type !== "childList" ||
          [...record.addedNodes, ...record.removedNodes].some(
            (node) =>
              !(
                node instanceof Element &&
                node.matches("[data-codex-dashboard-review-overlay]")
              ),
          )
        );
      });
      if (!records.length) return;
      if (!surface.isConnected || records.some((record) => record.attributeName === "open")) {
        mountSurface();
      }
      indexes = new WeakMap();
      anchor?.rebind(records);
      syncOverlays();
      for (const record of records) {
        if (record.type === "attributes") update(record.target);
        else record.addedNodes.forEach(scan);
      }
      if (records.some((record) => record.removedNodes.length)) {
        for (const element of originalTabIndex.keys()) {
          if (!element.isConnected) restore(element);
        }
      }
    });
    observer.observe(document, {
      childList: true,
      subtree: true,
      attributes: true,
      characterData: true,
      attributeFilter: [
        "id",
        "role",
        "value",
        "aria-label",
        "aria-controls",
        "scope",
        "open",
        "for",
        "data-annotate",
        "data-dashboard-block", "data-viz-container", "config",
      ],
    });
    signal.addEventListener("abort", () => {
      observer.disconnect();
      for (const root of roots) {
        root.adoptedStyleSheets = root.adoptedStyleSheets.filter(
          (sheet) => sheet !== hiddenTips,
        );
      }
      for (const element of originalTabIndex.keys()) restore(element);
    });
  }

  // Keep the Slides highlight and pin in the guest's coordinate space. A
  // top-layer overlay follows its CSS anchor through scrolling and resizing
  // without changing the selected element's border, background, or layout.
  const overlays = new Map();

  function syncOverlays() {
    const wanted = new Map();
    if ((listeners || comments) && document.body && "showPopover" in HTMLElement.prototype && CSS.supports("top: anchor(top)")) {
      if (comments) {
        for (const key of mode.dashboardCommentAnchors[mode.dashboardSelectedComment] ?? []) {
          const selected = locateComment(key);
          if (selected) wanted.set(selected, "hover");
        }
      }
      if (highlight?.isConnected) wanted.set(highlight, "hover");
      const markers = mode?.dashboardAnnotationMarkers;
      for (const note of Array.isArray(markers) ? markers : []) {
        const source = locate(note?.target);
        if (source) wanted.set(source, "saved");
      }
      const editing = locate(mode?.dashboardAnnotationTarget);
      if (editing) wanted.set(editing, "draft");
    }
    for (const [source, overlay] of overlays) {
      if (!wanted.has(source) || !overlay.isConnected) {
        overlay.remove();
        overlays.delete(source);
      }
    }
    for (const [source, kind] of wanted) {
      let overlay = overlays.get(source);
      if (!overlay) {
        overlay = document.createElement("div");
        overlay.setAttribute("data-codex-dashboard-review-overlay", kind);
        overlay.popover = "manual";
        (source.closest("dialog:modal") ?? document.body).append(overlay);
        overlay.showPopover({ source });
        overlays.set(source, overlay);
      }
      if (overlay.getAttribute("data-codex-dashboard-review-overlay") !== kind) {
        overlay.setAttribute("data-codex-dashboard-review-overlay", kind);
      }
      if (kind === "hover") {
        overlay.firstElementChild?.remove();
      } else {
        let pin = overlay.firstElementChild;
        if (!pin) {
          pin = document.createElement("button");
          pin.type = "button";
          pin.setAttribute("data-codex-dashboard-note-marker", "");
          pin.addEventListener("click", (event) => {
            if (!event.isTrusted) return;
            event.stopPropagation();
            select(source, false);
          });
          overlay.append(pin);
        }
        const disabled = kind === "draft";
        if (pin.disabled !== disabled) pin.disabled = disabled;
        const label = selectedTarget(source)?.label ?? "";
        if (pin.getAttribute("aria-label") !== label) pin.setAttribute("aria-label", label);
      }
    }
  }

  function sync() {
    const visible = !document.hidden && mode?.dashboardVisible !== false &&
      mode?.dashboardEditMode !== true;
    const active = visible && mode?.dashboardAnnotateMode === true;
    trackComments(visible ? mode?.dashboardCommentRevision : undefined);
    track(active ? mode.dashboardAnnotationTarget : null);
    if (active === Boolean(listeners)) {
      syncOverlays();
      return;
    }
    if (!active) {
      listeners.abort();
      listeners = undefined;
      mark(null);
      syncOverlays();
      lastClick = undefined;
      indexes = new WeakMap();
      return;
    }
    listeners = new AbortController();
    const options = { capture: true, signal: listeners.signal };
    enablePointerTargets(listeners.signal);
    enableKeyboardTargets(listeners.signal);
    syncOverlays();
    window.addEventListener(
      "focusin",
      (event) => mark(pick(event.target)),
      options,
    );
    window.addEventListener("focusout", () => mark(null), options);
    for (const name of ["pointerdown", "mousedown", "click"]) {
      window.addEventListener(name, intercept, options);
    }
    window.addEventListener(
      "keydown",
      (event) => {
        if (!event.isTrusted || event.isComposing || event.repeat) return;
        if (event.key === "Escape") {
          event.preventDefault();
          event.stopImmediatePropagation();
          void window.openai
            .callTool(tool, { type: "dashboard-escape" })
            .catch(() => {});
        } else if (event.key === "Enter" || event.key === " ") {
          const element = pick(event.target);
          if (!element) return;
          event.preventDefault();
          event.stopImmediatePropagation();
          select(element, event.shiftKey);
        }
      },
      options,
    );
  }

  window.addEventListener("openai:set_globals", (event) => {
    const globals = event.detail?.globals;
    if (globals && "sandboxDocumentState" in globals) {
      mode = globals.sandboxDocumentState;
      sync();
    }
  });
  document.addEventListener("visibilitychange", sync);
  sync();
})();
