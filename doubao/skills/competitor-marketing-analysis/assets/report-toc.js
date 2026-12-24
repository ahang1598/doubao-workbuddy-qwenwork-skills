/* Inline enhancement. Native anchors/details and all content work without it. */
(() => {
  const toc = document.querySelector('nav[data-report-toc]');
  const main = document.querySelector('.report-main');
  const printable = main ? Array.from(main.querySelectorAll('details')) : [];
  let printState = null;
  const beginPrint = () => {
    if (printState) return;
    printState = printable.map(detail => [detail, detail.open]);
    for (const detail of printable) detail.open = true;
  };
  const endPrint = () => {
    if (!printState) return;
    for (const [detail, wasOpen] of printState) detail.open = wasOpen;
    printState = null;
  };
  window.addEventListener('beforeprint', beginPrint);
  window.addEventListener('afterprint', endPrint);
  if (!toc) return;

  const responsive = toc.getAttribute('data-report-toc') === 'responsive-sidebar';
  const drawer = responsive ? toc.closest('.toc-drawer') : null;
  const sidebar = responsive ? toc.closest('.report-sidebar') : null;
  const wide = window.matchMedia('(min-width: 1280px)');
  const links = Array.from(toc.querySelectorAll('a[href^="#"]'));
  const entries = links.map(link => {
    let id;
    try { id = decodeURIComponent(link.hash.slice(1)); } catch (_) { return null; }
    return {link, target: document.getElementById(id)};
  }).filter(entry => entry && entry.target);
  const scroller = toc.querySelector('.toc-inner');
  let frame = 0;
  const offset = () => {
    if (!responsive) return Math.ceil(toc.getBoundingClientRect().height);
    if (wide.matches) return 0;
    const summary = drawer && drawer.querySelector('summary');
    return Math.ceil(summary ? summary.getBoundingClientRect().height + 12 : 56);
  };
  const update = () => {
    frame = 0;
    const height = offset();
    document.documentElement.style.setProperty('--toc-height', `${height}px`);
    let active = entries[0];
    for (const entry of entries) {
      if (entry.target.getBoundingClientRect().top <= height + 32) active = entry;
    }
    const root = document.documentElement;
    if (window.scrollY > 0 && window.scrollY + window.innerHeight >= root.scrollHeight - 2) {
      active = entries[entries.length - 1];
    }
    for (const entry of entries) {
      const wasCurrent = entry.link.getAttribute('aria-current') === 'location';
      const isCurrent = entry === active;
      if (isCurrent) entry.link.setAttribute('aria-current', 'location');
      else entry.link.removeAttribute('aria-current');
      if (isCurrent && !wasCurrent) {
        const item = entry.link.getBoundingClientRect();
        if (responsive && wide.matches && sidebar) {
          const bounds = sidebar.getBoundingClientRect();
          if (item.top < bounds.top) sidebar.scrollTop -= bounds.top - item.top + 8;
          else if (item.bottom > bounds.bottom) sidebar.scrollTop += item.bottom - bounds.bottom + 8;
        } else if (!responsive && scroller) {
          const bounds = scroller.getBoundingClientRect();
          if (item.left < bounds.left) scroller.scrollLeft -= bounds.left - item.left + 10;
          else if (item.right > bounds.right) scroller.scrollLeft += item.right - bounds.right + 10;
        }
      }
    }
  };
  const schedule = () => {
    if (!frame) frame = window.requestAnimationFrame(update);
  };
  const setDrawer = () => {
    if (drawer) drawer.open = wide.matches;
    schedule();
  };
  if (drawer) {
    drawer.open = wide.matches;
    drawer.addEventListener('toggle', schedule);
    for (const entry of entries) {
      entry.link.addEventListener('click', () => {
        if (!wide.matches) drawer.open = false;
        schedule();
      });
    }
    if (wide.addEventListener) wide.addEventListener('change', setDrawer);
    else if (wide.addListener) wide.addListener(setDrawer);
  }
  window.addEventListener('scroll', schedule, {passive: true});
  window.addEventListener('resize', schedule);
  window.addEventListener('hashchange', schedule);
  if ('ResizeObserver' in window) new window.ResizeObserver(schedule).observe(sidebar || toc);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(schedule);
  update();
})();
