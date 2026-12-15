// Evaluate in the current tab after navigation and playback.
(() => {
  const page = new URL(location.href);
  if (!['https:', 'http:'].includes(page.protocol)) throw Error('INVALID_BROWSER_SOURCE');
  const room = /\/([0-9]+)\/?$/.exec(page.pathname);
  const observation = {page_url: page.href, captured_at: Date.now(), page_title: document.title.slice(0, 100)};
  const ended = /^(?:直播已结束|本场直播已结束|直播已停播|主播已下播|已下播|已停播)[。！!]?$/;
  try {
    // An ended recommendation can share the page with the active room.
    const playerSelector = '[class*="player" i], [data-live-player]';
    const roomRoot = room && document.querySelector(`[data-room-id="${room[1]}"]`);
    const root = roomRoot || document.querySelector('main, [role="main"]');
    const players = root?.matches(playerSelector) ? [root] : [...(root?.querySelectorAll(playerSelector) || [])];
    const belongsToRoom = node => {
      const owner = node.closest('[data-room-id]');
      return (!owner || !room || owner.getAttribute('data-room-id') === room[1]) &&
        !node.closest('a, aside, [class*="recommend" i]') && node.getClientRects().length;
    };
    const primary = players.filter(belongsToRoom);
    const outer = primary.filter(node => !primary.some(other => other !== node && other.contains(node)));
    const notices = outer.length === 1 ? outer[0].querySelectorAll('[class*="end" i], [class*="status" i], [class*="mask" i], [role="status"], [data-live-status]') : [];
    for (const notice of notices) {
      if (!belongsToRoom(notice) || getComputedStyle(notice).visibility !== 'visible') continue;
      if ((notice.innerText || '').split(/\r?\n/).some(line => ended.test(line.trim()))) {
        return {...observation, status: 'not_live', media_urls: []};
      }
    }
  } catch { /* DOM inspection may be unavailable. Continue with source extraction. */ }
  const videos = [...document.querySelectorAll('video')].filter(v =>
    !v.paused && !v.ended && v.readyState >= 2 && v.getClientRects().length);
  if (videos.length !== 1) return {...observation, playing: false, media_urls: []};
  const isFlv = value => {
    try {
      const u = new URL(value);
      return ['http:', 'https:'].includes(u.protocol) && !u.username && !u.password && !u.hash
        && /\.flv$/i.test(u.pathname) && !u.searchParams.getAll('only_audio').includes('1');
    } catch { return false; }
  };
  const current = videos[0].currentSrc;
  if (isFlv(current)) return {...observation, playing: true, player_url: current, media_urls: [current]};
  let resources = [];
  try { resources = performance.getEntriesByType('resource').map(entry => entry.name).filter(isFlv); } catch {}
  return {...observation, playing: true, media_urls: [...new Set(resources)].slice(-64)};
})()
