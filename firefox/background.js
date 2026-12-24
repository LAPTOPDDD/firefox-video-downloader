const media = new Map();
const http = s => typeof s === 'string' && /^https?:\/\//i.test(s) && s.length < 16384;
browser.webRequest.onBeforeRequest.addListener(d => {
  if (d.type === 'main_frame') media.delete(d.tabId);
}, {urls:['<all_urls>'], types:['main_frame']});
browser.tabs.onRemoved.addListener(id => media.delete(id));
browser.webRequest.onHeadersReceived.addListener(d => {
  if (d.tabId < 0 || !http(d.url)) return;
  const mime = d.responseHeaders.find(h => h.name.toLowerCase() === 'content-type')?.value || '';
  const path = new URL(d.url).pathname;
  const stream = /\.(m3u8|mpd)$/i.test(path) || /mpegurl|dash\+xml/i.test(mime);
  if (/\.(ts|m4s|cmfv|cmfa|aac)$/i.test(path) || /^video\/mp2t/i.test(mime)) return;
  const videoMime = /^video\//i.test(mime) || (/^application\/octet-stream/i.test(mime) &&
    (d.type === 'media' || /video|stream|manifest|playlist/i.test(path)));
  const namedVideo = /\.(mp4|webm|mov|m4v|mkv)$/i.test(path);
  if (!stream && (!namedVideo && !videoMime || /(?:^|[\/_.-])(?:init|chunk|seg(?:ment)?|frag)[_.-]?\d*\./i.test(path))) return;
  const recent = (media.get(d.tabId) || []).filter(x => x.url !== d.url);
  recent.unshift({url:d.url, frame:d.frameId, stream, time:Date.now()});
  media.set(d.tabId, recent.slice(0, 48));
}, {urls:['http://*/*','https://*/*'], types:['media','xmlhttprequest','other']}, ['responseHeaders']);

function error(message) {
  browser.notifications.create({type:'basic', title:'Скачать видео', message, iconUrl:browser.runtime.getURL('video.svg')});
}
async function start(info, tab) {
  const frameId = info?.frameId || 0;
  const page = tab.url || info?.pageUrl;
  const frame = http(info?.frameUrl) ? info.frameUrl : page;
  if (!http(page)) return error('Откройте веб-страницу с видео.');
  const src = await browser.tabs.sendMessage(tab.id, info ? 'menu' : 'toolbar', {frameId}).catch(() => []);
  const direct = [info?.mediaType === 'video' && info.srcUrl, ...(src?.direct || [])].filter(http);
  // A video element may live in an iframe different from the frame where the
  // context menu was opened. Keep all recent media from this tab.
  const recent = (media.get(tab.id) || []).filter(x => Date.now()-x.time < 1800000);
  const local = recent.filter(x => x.frame === frameId);
  const extra = recent.filter(x => x.frame !== frameId);
  const candidates = [...local.filter(x => x.stream).map(x => x.url),
    ...local.filter(x => !x.stream).map(x => x.url), ...(src?.resources || []),
    ...extra.map(x => x.url)];
  const known = /(^|\.)(youtube\.com|youtu\.be|vimeo\.com|rutube\.ru|vkvideo\.ru|tiktok\.com)$/i.test(new URL(frame).hostname);
  const mediaUrls = [...new Set([...direct,...candidates].filter(http))].slice(0,8);
  const urls = [...new Set((known ? [frame] : []).concat(mediaUrls, frame, page).filter(http))];
  try {
    const reply = await browser.runtime.sendNativeMessage('local.video_menu', {urls, frame, title:(tab.title || '').slice(0,160)});
    if (!reply.ok) error('Не удалось запустить загрузчик. Запустите install.cmd.');
  } catch (e) { error('Нет связи с приложением. Запустите install.cmd. ' + e.message); }
}
browser.menus.create({id:'download', title:'Скачать видео', contexts:['all'], documentUrlPatterns:['http://*/*','https://*/*']});
browser.menus.onClicked.addListener((info, tab) => start(info, tab));
browser.browserAction.onClicked.addListener(tab => start(null, tab));
