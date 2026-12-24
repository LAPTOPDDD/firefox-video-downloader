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
  const resources = performance.getEntriesByType('resource').map(e => e.name).reverse().filter(u =>
    /^https?:\/\//i.test(u) && /\.(?:mp4|webm|mov|m4v|m3u8|mpd)(?:[?#]|$)/i.test(u));
  const direct = msg === 'menu' && Date.now()-when < 60000 && selected.length ? selected :
    sources(playing.length === 1 ? playing[0] : null);
  return Promise.resolve({direct, resources:[...new Set(resources)].slice(0,12)});
});
