// A view-local display preference; the authoritative graph retains all facts.
export function createOptionalPlaces(graph) {
  const enabled = new Set();
  const ids = view => view.optionalPlaceElementIds || [];
  const empty = new Set();
  const defaults = new Map(graph.views.map(view => [view.id, new Set(ids(view))]));
  const hidden = view => enabled.has(view.id) ? empty : defaults.get(view.id) || empty;
  function uiGraph() {
    return { ...graph, views: graph.views.map(view => {
      const excluded = hidden(view);
      if (!excluded.size) return view;
      return { ...view, ui: { ...view.ui, sections: view.ui.sections.map(section => {
        const items = section.items.filter(item => !excluded.has(item.elementId) && !excluded.has(item.ownerElementId));
        return { ...section, items, empty: items.length === 0 && section.items.length > 0 };
      }) } };
    }) };
  }
  return { ids, hidden, uiGraph, enabled: view => enabled.has(view.id),
    setEnabled(view, value) { if (value) enabled.add(view.id); else enabled.delete(view.id); } };
}
