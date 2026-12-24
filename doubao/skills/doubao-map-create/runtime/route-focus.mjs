/** Independent candidate selection for each explicitly supplied route target. */
export function createRouteFocus(graph) {
  const choices = new Map();
  const elements = new Map(graph.elements.map(element => [element.id, element]));
  const contextOnly = new Map(graph.views.map(view => {
    const background = new Set((view.detail?.routes || []).filter(route => route.properties?.osmDisplayRole === 'context').map(route => route.id));
    const routeIds = (view.elementIds || []).map(id => elements.get(id)?.businessRef).filter(ref => ref?.type === 'route').map(ref => ref.id);
    return [view.id, routeIds.length > 0 && routeIds.every(id => background.has(id))];
  }));
  // Render series may differ for solid/gap styling; selection follows route identity.
  const selectionSeries = new Map();
  for (const element of graph.elements) {
    if (element.businessRef?.type !== 'route' || !element.seriesId) continue;
    const key = `${element.viewId}:${element.businessRef.id}`;
    if (!selectionSeries.has(key) || element.geometryStatus !== 'schematic')
      selectionSeries.set(key, element.seriesId);
  }
  const routeInfo = (view, id) => (view.detail?.routes || []).find(route => route.id === id)?.properties;
  const key = (view, family) => `${view.id}:${family}`;
  const chosen = (view, family) => {
    const id = key(view, family);
    if (!choices.has(id)) {
      const routes = (view.detail?.routes || []).filter(route => route.properties?.routeFamily === family)
        .sort((a, b) => a.properties.candidateIndex - b.properties.candidateIndex);
      if (routes[0]) choices.set(id, routes[0].id);
    }
    return choices.get(id);
  };
  return {
    selectionSeries(element) {
      return element?.businessRef?.type === 'route'
        ? selectionSeries.get(`${element.viewId}:${element.businessRef.id}`) || element.seriesId
        : element?.seriesId;
    },
    select(view, element) {
      const id = element?.businessRef?.type === 'route' ? element.businessRef.id : null;
      const info = routeInfo(view, id);
      if (!info?.routeFamily) return false;
      choices.set(key(view, info.routeFamily), id);
      return true;
    },
    props(view, element) {
      const info = element.businessRef?.type === 'route' ? routeInfo(view, element.businessRef.id) : null;
      if (info?.osmDisplayRole === 'context') {
        const prominent = contextOnly.get(view.id);
        return { zIndex: 45, width: prominent ? 3 : 1, outlineWidth: 0,
          style: { ...element.props.style, color: prominent ? '#718581' : '#8B9D97', opacity: prominent ? 0.9 : 0.55 } };
      }
      if (!info?.routeFamily) return {};
      const active = chosen(view, info.routeFamily) === element.businessRef.id;
      if (active) return { zIndex: 110 };
      return { zIndex: 50, width: 2, outlineWidth: 0, label: undefined,
        style: { ...element.props.style, color: '#718581', opacity: 0.7 } };
    },
    state() { return Object.fromEntries(choices); },
  };
}
