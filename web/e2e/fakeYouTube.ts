import type { BrowserContext } from '@playwright/test'

/** A local replacement for https://www.youtube.com/iframe_api so the tests run offline. */
const FAKE_API = `
(function () {
  window.__yt = { calls: [] };
  function Player(host, options) {
    var self = this;
    this.options = options;
    var frame = document.createElement('iframe');
    frame.setAttribute('title', 'fake youtube');
    frame.setAttribute('src', 'about:blank');
    frame.style.width = '100%';
    frame.style.height = '100%';
    frame.style.border = '0';
    var el = typeof host === 'string' ? document.getElementById(host) : host;
    el.replaceWith(frame);
    this.frame = frame;
    window.__yt.player = this;
    setTimeout(function () { options.events && options.events.onReady && options.events.onReady({ target: self }); }, 0);
  }
  Player.prototype.getIframe = function () { return this.frame; };
  Player.prototype.getCurrentTime = function () { return this.t || 0; };
  Player.prototype.seekTo = function (s) { this.t = s; window.__yt.calls.push(['seekTo', s]); };
  Player.prototype.playVideo = function () {
    window.__yt.calls.push(['playVideo']);
    var e = this.options.events; e && e.onStateChange && e.onStateChange({ data: 1 });
  };
  Player.prototype.pauseVideo = function () {
    window.__yt.calls.push(['pauseVideo']);
    var e = this.options.events; e && e.onStateChange && e.onStateChange({ data: 2 });
  };
  Player.prototype.stopVideo = function () { window.__yt.calls.push(['stopVideo']); };
  Player.prototype.loadVideoById = function () { window.__yt.calls.push(['loadVideoById']); };
  Player.prototype.cueVideoById = function () { window.__yt.calls.push(['cueVideoById']); };
  Player.prototype.destroy = function () { window.__yt.calls.push(['destroy']); };
  window.YT = { Player: Player, PlayerState: { UNSTARTED: -1, ENDED: 0, PLAYING: 1, PAUSED: 2, BUFFERING: 3, CUED: 5 } };
  if (typeof window.onYouTubeIframeAPIReady === 'function') window.onYouTubeIframeAPIReady();
})();
`

export async function stubYouTube(context: BrowserContext) {
  await context.route('https://www.youtube.com/iframe_api', (route) =>
    route.fulfill({ contentType: 'text/javascript', body: FAKE_API }),
  )
  // Any other request to YouTube fails the test: the game must not need the network here.
  await context.route(/https:\/\/(www\.)?(youtube|youtube-nocookie|ytimg|googlevideo)\.com\/.*/, (route) => {
    if (route.request().url().endsWith('/iframe_api')) return route.fallback()
    return route.abort()
  })
}
