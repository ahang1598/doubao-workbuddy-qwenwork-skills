// Background is identified by data semantics, never by line colour or geometry.
export function createBackgroundNetwork(graph) {
  const disabled = new Set();
  const elements = new Map(graph.elements.map(element => [element.id, element]));
  const byView = new Map(graph.views.map(view => {
    const routes = new Set((view.detail?.routes || [])
      .filter(route => route.properties?.osmDisplayRole === 'context').map(route => route.id));
    return [view.id, new Set(view.elementIds.filter(id => {
      const ref = elements.get(id)?.businessRef;
      return ref?.type === 'route' && routes.has(ref.id);
    }))];
  }));
  const empty = new Set();
  const ids = view => byView.get(view.id) || empty;
  function viewport(view, input = view.viewport) {
    if (input.strategy !== 'fit-elements') return input;
    const scope = input.elementIds || view.elementIds;
    const primary = scope.filter(id => !ids(view).has(id));
    // A background-only map still needs its own camera extent.
    return primary.length ? { ...input, elementIds: primary } : input;
  }
  function uiGraph(input) {
    return { ...input, views: input.views.map(view => {
      if (!disabled.has(view.id)) return view;
      const excluded = ids(view);
      return { ...view, ui: { ...view.ui, sections: view.ui.sections.map(section => {
        const items = section.items.filter(item => !excluded.has(item.elementId) && !excluded.has(item.ownerElementId));
        return { ...section, items, empty: items.length === 0 && section.items.length > 0 };
      }) } };
    }) };
  }
  const layoutPolicy = view => ({ ...view.layoutPolicy, excludedElementIds: [...new Set([...(view.layoutPolicy?.excludedElementIds || []), ...ids(view)])] });
  return { ids, viewport, uiGraph, layoutPolicy,
    enabled: view => !disabled.has(view.id),
    hidden: view => disabled.has(view.id) ? ids(view) : empty,
    setEnabled(view, value) { if (value) disabled.delete(view.id); else disabled.add(view.id); }
  };
}
