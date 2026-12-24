// Offline player for an article's illustrated sequence. CSS describes each figure's visual states.
(() => {
  for (const figure of document.querySelectorAll('figure[data-article-demo]')) {
    const phases = JSON.parse(figure.dataset.articleDemo);
    const play = figure.querySelector('[data-demo-play]');
    const reset = figure.querySelector('[data-demo-reset]');
    const status = figure.querySelector('[data-demo-status]');
    const initial = status.textContent;
    const timers = new Set();
    function show(index, label) {
      figure.dataset.demoPhase = String(index);
      status.textContent = label;
    }
    function rewind() {
      for (const timer of timers) clearTimeout(timer);
      timers.clear();
      show(0, initial);
      play.disabled = false;
      reset.disabled = true;
    }
    play.addEventListener('click', () => {
      play.disabled = true;
      reset.disabled = false;
      phases.forEach(([at, label], index) => {
        if (at === 0) {
          show(index + 1, label);
        } else {
          const timer = setTimeout(() => {
            timers.delete(timer);
            show(index + 1, label);
          }, at);
          timers.add(timer);
        }
      });
    });
    reset.addEventListener('click', rewind);
    rewind();
  }
})();
