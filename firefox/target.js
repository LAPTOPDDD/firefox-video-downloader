let selected, when;
function sources(v) {
  return v ? [v.currentSrc, v.src, ...Array.from(v.querySelectorAll('source'), s => s.src)].filter(Boolean) : [];
}
window.addEventListener('contextmenu', e => {
  if (!e.isTrusted) return;
  const video = e.composedPath().find(el => el instanceof HTMLVideoElement) ||
    document.elementsFromPoint(e.clientX, e.clientY).find(el => el instanceof HTMLVideoElement);
  selected = sources(video);
  when = Date.now();
}, true);
browser.runtime.onMessage.addListener(msg => {
  if (msg !== 'menu' && msg !== 'toolbar') return;
  const playing = [...document.querySelectorAll('video')].filter(v => !v.paused && !v.ended);
  return Promise.resolve(msg === 'menu' && Date.now()-when < 60000 && selected.length ? selected :
    sources(playing.length === 1 ? playing[0] : null));
});
