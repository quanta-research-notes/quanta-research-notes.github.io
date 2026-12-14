// Each cut starts from the same point. A second tap stops it for a fresh listen.
(() => {
  const rows = Array.from(document.querySelectorAll('.take'));
  const ja = document.documentElement.lang === 'ja';
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let active = null;
  let frame = 0;

  function reset() {
    if (!active) return;
    const { audio, button, cursor } = active;
    active = null;
    cancelAnimationFrame(frame);
    audio.pause();
    button.classList.remove('is-on');
    button.setAttribute('aria-label', button.dataset.play);
    cursor.setAttribute('x', '0');
  }

  function trace() {
    if (!active || reduceMotion.matches) return;
    const { audio, button, cursor } = active;
    const x = Math.min(298, 300 * audio.currentTime / Number(button.dataset.scale));
    cursor.setAttribute('x', String(x));
    frame = requestAnimationFrame(trace);
  }

  rows.forEach(row => {
    const button = row.querySelector('button');
    const audio = row.querySelector('audio');
    const fallback = row.querySelector('.fallback');
    const cursor = button.querySelector('.cursor');
    const notice = row.querySelector('.notice');
    if (!audio.canPlayType || !audio.canPlayType('audio/mpeg')) return;

    function fail(run) {
      if (run !== active) return;
      reset();
      notice.textContent = ja ? '再生できない場合は、音のリンクを開いてください。' :
        'If playback fails, open the audio link below.';
      button.hidden = true;
      fallback.hidden = false;
      fallback.focus();
    }

    button.addEventListener('click', () => {
      const stop = active?.audio === audio;
      reset();
      if (stop) return;
      const run = { audio, button, cursor };
      active = run;
      button.classList.add('is-on');
      button.setAttribute('aria-label', button.dataset.stop);
      try {
        audio.currentTime = 0;
        const started = audio.play();
        if (started) started.catch(() => fail(run));
        trace();
      } catch {
        fail(run);
      }
    });
    audio.addEventListener('ended', () => {
      if (active?.audio === audio && audio.ended) reset();
    });
    audio.addEventListener('pause', () => {
      if (active?.audio === audio && audio.paused) reset();
    });
    audio.addEventListener('error', () => {
      if (active?.audio === audio) fail(active);
    });
    audio.hidden = true;
    fallback.hidden = true;
    button.hidden = false;
  });
  window.addEventListener('pagehide', reset);
})();
