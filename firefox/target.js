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
  const resources = performance.getEntriesByType('resource').map(e => e.name).filter(u =>
    /^https?:\/\//i.test(u) && (/(?:\.m3u8|\.mpd)(?:[?#]|$)/i.test(u) ||
      /\.(?:mp4|webm|mov|m4v|ts|m3u8)(?:[?#]|$)/i.test(u) ||
      /(?:video|stream|media|manifest|playlist|segment|chunk)/i.test(u)));
  return Promise.resolve([...new Set((msg === 'menu' && Date.now()-when < 60000 ? selected : [])
    .concat(sources(playing.length === 1 ? playing[0] : null), resources))]);
});
