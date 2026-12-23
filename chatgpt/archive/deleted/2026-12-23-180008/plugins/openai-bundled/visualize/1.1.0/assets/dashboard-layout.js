(() => {
  let documentState = window.openai?.sandboxDocumentState;
  let removedDraft = false;

  async function reportLayout(layout) {
    await window.openai.callTool("__codex_dashboard_layout_change__", {
      resetKey: documentState.dashboardLayoutResetKey,
      layout,
    });
    return layout;
  }

  function connect(grid) {
    let stagedLayout;

    function reset() {
      if (!stagedLayout) return;
      stagedLayout = undefined;
      grid.layout = [];
    }

    // Pinned grids clear card positions before measuring the new layout.
    // Keep the scroll range from collapsing while the grid is rebuilt.
    function setEditable(editable) {
      if (!grid.active || grid.editable === editable) {
        grid.editable = editable;
        return;
      }
      const height = getComputedStyle(grid).height;
      const previousMinHeight = grid.style.minHeight;
      const priority = grid.style.getPropertyPriority("min-height");
      grid.style.setProperty("min-height", height, "important");
      try {
        grid.editable = editable;
      } finally {
        grid.style.setProperty("min-height", previousMinHeight, priority);
      }
    }

    function syncMode(active, editable) {
      grid.toggleAttribute("data-dashboard-block-actions", Boolean(
        active && documentState?.dashboardPageUrl && !documentState.dashboardAnnotateMode,
      ));
      grid.active = active;
      const reorder = active && documentState?.dashboardCanReorder === true &&
        !documentState.dashboardAnnotateMode;
      // Numbered Pages predate grip-only mode. Keep content presses passive
      // through pressContent and continue gating destructive actions on Edit.
      const legacy = grid.localName === "experimental-dash-layout";
      grid.toggleAttribute("data-dashboard-reorder", reorder && !legacy);
      setEditable(editable || (reorder && legacy));
      grid.toggleAttribute("data-dashboard-direct-editing", editable);
    }

    async function changed(event) {
      const layout = event.detail?.layout;
      if (event.target !== grid || !grid.active ||
          (!grid.editable && !grid.hasAttribute("data-dashboard-reorder")) ||
          !Array.isArray(layout)) {
        return;
      }
      // A refused move falls back to the last accepted move in gesture order.
      const previous = stagedLayout;
      const next = reportLayout(layout).catch(() => previous);
      stagedLayout = next;
      const accepted = await next;
      if (stagedLayout === next && accepted !== layout) {
        grid.layout = accepted ?? [];
      }
    }

    // Pinned grids can start a move anywhere on a block. Let presses outside
    // the handles reach their original target without starting a move.
    let restoreEditing;
    function pressContent(event) {
      if (!grid.editable || event.button !== 0 || !event.isPrimary) return;
      const path = event.composedPath();
      const block = path.find(
        (node) => node instanceof Element && node.parentElement === grid,
      );
      // Rebuilding the grid mid-press can move table rows or detach legend buttons.
      if (
        !block ||
        path.some(
          (node) =>
            node instanceof Element &&
            ((node.parentElement === block && node.slot === "layout-controls") ||
              node.matches('tbody button, [data-plot-layout-key^="series:"]')),
        )
      )
        return;
      setEditable(false);
      restoreEditing = setTimeout(sync, 0);
    }
    grid.addEventListener("pointerdown", pressContent, true);

    function disconnect() {
      if (stagedLayout) removedDraft = true;
      grid.active = false;
      grid.editable = false;
      reset();
      grid.removeAttribute("data-dashboard-direct-editing");
      grid.removeAttribute("data-dashboard-reorder");
      grid.removeAttribute("data-dashboard-block-actions");
      clearTimeout(restoreEditing);
      grid.removeEventListener("pointerdown", pressContent, true);
      window.removeEventListener("layoutchange", changed, true);
    }

    window.addEventListener("layoutchange", changed, true);
    return { grid, syncMode, reset, disconnect };
  }

  function bindBlockActions() {
    const blocks = "dash-block, experimental-dash-block";
    function canDelete() {
      const model = window.openai.widgetState?.modelContent;
      return documentState?.dashboardEditMode === true &&
        (model == null || (typeof model === "object" && !Array.isArray(model)));
    }

    function canActOn(block) {
      return !document.hidden && documentState?.dashboardVisible !== false &&
        !documentState?.dashboardAnnotateMode &&
        block instanceof HTMLElement && block.matches(blocks) && block.id &&
        block.isConnected && document.querySelectorAll(`[id="${CSS.escape(block.id)}"]`).length === 1;
    }

    function blockActions(event) {
      const block = event.target;
      if (!canActOn(block)) return;
      const pageUrl = documentState?.dashboardPageUrl;
      // Same fragment alphabet and length as the Page router (PAGE_ID_PATTERN).
      if (pageUrl && block.parentElement === binding?.grid &&
          /^[A-Za-z0-9][A-Za-z0-9._~-]{0,199}$/u.test(block.id)) {
        event.detail.actions.copyLink = {
          text() {
            const url = new URL(pageUrl);
            url.hash = block.id;
            return url.href;
          },
        };
      }
      if (canDelete()) {
        event.detail.actions.delete = { run: () => confirmDelete(block) };
      }
    }

    function confirmDelete(block) {
      const dialog = document.createElement("dialog");
      const message = document.createElement("p");
      const heading = block.getAttribute("heading");
      message.textContent = heading
        ? "Delete “" + heading + "” from this dashboard?"
        : "Delete this block from this dashboard?";
      dialog.setAttribute("aria-label", "Delete block");
      const cancel = document.createElement("button");
      cancel.textContent = "Cancel";
      cancel.onclick = () => dialog.close();
      const remove = document.createElement("button");
      remove.textContent = "Delete";
      const error = document.createElement("p");
      error.setAttribute("role", "alert");
      error.hidden = true;
      remove.onclick = async (event) => {
        if (!event.isTrusted) return;
        if (!canActOn(block) || !canDelete()) {
          dialog.close();
          return;
        }
        const model = window.openai.widgetState?.modelContent;
        const deleted = Array.isArray(model?.deletedBlocks) ? model.deletedBlocks : [];
        remove.disabled = true;
        try {
          await window.openai.setWidgetState({
            modelContent: { ...model, deletedBlocks: [...new Set([...deleted, block.id])] },
          });
          dialog.close();
        } catch {
          remove.disabled = false;
          error.textContent = "Could not delete this block. Try again.";
          error.hidden = false;
        }
      };
      dialog.append(message, error, cancel, remove);
      dialog.addEventListener("close", () => dialog.remove(), { once: true });
      document.body.append(dialog);
      dialog.showModal();
    }
    document.addEventListener("dashboard-block-actions", blockActions);

    // Keep authored nodes available to scripts and Undo, including outside a grid.
    let deleted = new Set();
    const observer = new MutationObserver(sync);
    function sync() {
      const ids = documentState?.dashboardDeletedBlocks;
      if (!deleted.size && !ids?.length) return;
      const previous = deleted;
      deleted = new Set(Array.isArray(ids) ? ids : []);
      observer.disconnect();
      if (deleted.size && binding) observer.observe(binding.grid, { childList: true });
      for (const id of new Set([...previous, ...deleted])) {
        const block = typeof id === "string" && document.getElementById(id);
        if (!block || !block.matches(blocks)) continue;
        const removed = deleted.has(id);
        block.toggleAttribute("data-dashboard-deleted", removed);
        if (removed) observer.observe(block.parentElement, { childList: true });
        // Legacy grids and standalone blocks only honor hidden. Distinguish
        // our value from a tab's own hidden flag so Undo preserves tab state.
        if (removed && block.parentElement.localName !== "dash-layout") {
          if (!block.hidden) block.setAttribute("hidden", "dashboard-deleted");
          observer.observe(block, { attributes: true, attributeFilter: ["hidden"] });
        } else if (block.getAttribute("hidden") === "dashboard-deleted") {
          block.hidden = false;
        }
      }
    }
    return {
      sync,
      disconnect() {
        observer.disconnect();
        document.removeEventListener("dashboard-block-actions", blockActions);
      },
    };
  }

  const names = ["experimental-dash-layout", "dash-layout"];
  const selector = names.map((name) => name + ":defined").join(",");
  let binding;
  let stopped = false;
  const actions = bindBlockActions();
  actions.sync();

  function sync() {
    const active = !document.hidden && documentState?.dashboardVisible !== false;
    const editable = active && documentState?.dashboardEditMode === true;
    actions.sync();
    binding?.syncMode(active, editable);
    if (editable && removedDraft) {
      removedDraft = false;
      // Replacing the grid invalidates its staged layout.
      void reportLayout([]).catch(() => {});
    }
  }

  function bind(grid) {
    if (grid !== binding?.grid) {
      binding?.disconnect();
      binding = grid && connect(grid);
    }
    observer.disconnect();
    if (grid) {
      // Only removal or reparenting matters. Updates inside a chart cannot wake this observer.
      for (let parent = grid.parentNode; parent; parent = parent.parentNode) {
        observer.observe(parent, { childList: true });
      }
    } else {
      observer.observe(document, { childList: true, subtree: true });
    }
    sync();
  }

  function findGrid() {
    if (stopped) return;
    const grid = binding?.grid;
    bind(
      grid?.getRootNode() === document
        ? grid
        : document.querySelector(selector),
    );
  }

  const observer = new MutationObserver((records) => {
    if (binding) {
      findGrid();
      return;
    }
    // Until a grid mounts, search just the inserted subtrees.
    for (const record of records) {
      for (const node of record.addedNodes) {
        if (!(node instanceof Element) || node.getRootNode() !== document)
          continue;
        const candidate = node.matches(selector)
          ? node
          : node.querySelector(selector);
        if (candidate) {
          bind(candidate);
          return;
        }
      }
    }
  });

  function receive(event) {
    const globals = event.detail?.globals;
    if (!globals || !("sandboxDocumentState" in globals)) return;
    const next = globals.sandboxDocumentState;
    if (documentState?.dashboardLayoutResetKey !== next?.dashboardLayoutResetKey) {
      removedDraft = false;
      binding?.reset();
    }
    documentState = next;
    sync();
  }

  function hide(event) {
    if (event.persisted) return;
    stopped = true;
    actions.disconnect();
    observer.disconnect();
    binding?.disconnect();
    binding = null;
    window.removeEventListener("openai:set_globals", receive);
    document.removeEventListener("visibilitychange", sync);
    window.removeEventListener("pageshow", sync);
    window.removeEventListener("pagehide", hide);
  }

  window.addEventListener("openai:set_globals", receive);
  document.addEventListener("visibilitychange", sync);
  window.addEventListener("pageshow", sync);
  window.addEventListener("pagehide", hide);
  // Static dashboards need no DOM observer. Start watching only after a supported
  // module has actually registered its custom element in this guest.
  for (const name of names)
    void customElements.whenDefined(name).then(findGrid);
})();
