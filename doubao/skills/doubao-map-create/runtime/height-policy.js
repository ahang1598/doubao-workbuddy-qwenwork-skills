{
  const root = document.documentElement;
  const policy = root.dataset.mapHeightPolicy;
  const applyHeight = () => {
    const usableViewport = window.innerHeight >= 720;
    const mode = policy === 'auto' ? (usableViewport ? 'viewport' : 'fallback') : policy;
    root.dataset.mapHeightMode = mode;
    if (mode === 'fixed') return;
    root.style.setProperty('--map-height', mode === 'viewport'
      ? (CSS.supports('height', '100dvh') ? '100dvh' : '100vh')
      : '720px');
    root.style.height = 'var(--map-height)';
  };
  applyHeight();
  if (policy === 'auto') {
    window.addEventListener('resize', applyHeight);
    window.addEventListener('pageshow', applyHeight);
  }
}
