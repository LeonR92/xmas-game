"""Browser play test: the YouTube IFrame API on a page served from http://localhost."""

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import Browser, Playwright, sync_playwright
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from xmas_pipeline.models import PlayResult

VIDEO_ID_PATTERN = re.compile(r"[\w-]{1,32}")
PLAYER_PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>play test</title></head>
<body><div id="player"></div>
<script>
window.pipelineResult = null;
var videoId = __VIDEO_ID__;
function onYouTubeIframeAPIReady() {
  new YT.Player('player', {
    videoId: videoId,
    playerVars: {autoplay: 1, mute: 1, playsinline: 1},
    events: {
      onReady: function (event) { event.target.mute(); event.target.playVideo(); },
      onStateChange: function (event) {
        if (event.data === 1 && window.pipelineResult === null) {
          window.pipelineResult = {status: 'playing', code: null};
        }
      },
      onError: function (event) {
        window.pipelineResult = {status: 'error', code: event.data};
      }
    }
  });
}
var tag = document.createElement('script');
tag.src = 'https://www.youtube.com/iframe_api';
document.head.appendChild(tag);
</script></body></html>
"""


def build_player_page(video_id: str) -> str:
    literal = json.dumps(video_id).replace("</", "<\\/")
    return PLAYER_PAGE.replace("__VIDEO_ID__", literal)


class PlayerPageHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        query = parse_qs(urlparse(self.path).query)
        video_id = query.get("v", [""])[0]
        if not VIDEO_ID_PATTERN.fullmatch(video_id):
            self.send_error(400)
            return
        body = build_player_page(video_id).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        return None


class PlaywrightPlayChecker:
    """Starts a local server and a headless Chromium on first use. Call close() at the end."""

    def __init__(self, timeout_seconds: float = 20.0) -> None:
        self.timeout_seconds = timeout_seconds
        self.server: ThreadingHTTPServer | None = None
        self.playwright: Playwright | None = None
        self.browser: Browser | None = None

    def start(self) -> tuple[ThreadingHTTPServer, Browser]:
        if self.server is None:
            self.server = ThreadingHTTPServer(("127.0.0.1", 0), PlayerPageHandler)
            threading.Thread(target=self.server.serve_forever, daemon=True).start()
        if self.browser is None:
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(
                headless=True, args=["--autoplay-policy=no-user-gesture-required"]
            )
        return self.server, self.browser

    def check(self, video_id: str) -> PlayResult:
        server, browser = self.start()
        page = browser.new_page()
        try:
            page.goto(f"http://localhost:{server.server_port}/player.html?v={video_id}")
            try:
                page.wait_for_function(
                    "() => window.pipelineResult !== null", timeout=self.timeout_seconds * 1000
                )
            except PlaywrightTimeoutError:
                return PlayResult(status="timeout")
            outcome = page.evaluate("() => window.pipelineResult")
        finally:
            page.close()
        if outcome["status"] == "error":
            return PlayResult(status="error", error_code=outcome["code"])
        return PlayResult(status="playing")

    def close(self) -> None:
        if self.browser is not None:
            self.browser.close()
            self.browser = None
        if self.playwright is not None:
            self.playwright.stop()
            self.playwright = None
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
