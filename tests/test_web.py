"""The crawler must reach public addresses only, whatever DNS, redirects or proxies do."""

import http.server
import socket
import threading

import pytest

from reb.domain.errors import RebError
from reb.providers import web


@pytest.fixture
def site():
    """A small web site on 127.0.0.1 that records what was asked for."""
    asked = []

    class Handler(http.server.BaseHTTPRequestHandler):
        robots = (200, b"User-agent: *\nDisallow: /private\n")

        def do_GET(self):
            asked.append(self.path)
            status, body = self.robots if self.path == "/robots.txt" else (200, b"<title>Hi</title><a href='/private'>x</a>")
            self.send_response(status)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server.server_port, asked, Handler
    server.shutdown()
    server.server_close()


@pytest.fixture(autouse=True)
def no_proxy_settings(monkeypatch):
    for name in ("http_proxy", "https_proxy", "all_proxy", "no_proxy"):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.upper(), raising=False)
    monkeypatch.delenv("REB_ALLOW_PRIVATE_HOSTS", raising=False)
    monkeypatch.delenv("REB_ALLOW_PROXY", raising=False)


def rebind(monkeypatch):
    """Checked name: public. Connected name: 127.0.0.1."""
    real = socket.getaddrinfo

    def fake(host, port, *args, **kwargs):
        if host == "rebind.example":
            if port is None:
                return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0))]
            host = "127.0.0.1"
        return real(host, port, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", fake)


def test_a_name_that_changes_address_gets_nothing(site, monkeypatch):
    port, asked, _ = site
    rebind(monkeypatch)
    crawl = web.crawl(f"http://rebind.example:{port}/", delay=0)
    assert crawl.pages == [] and "127.0.0.1" in crawl.errors[0]
    assert asked == []  # neither the page nor robots.txt was requested


@pytest.mark.parametrize("address, public", [
    ("93.184.216.34", True), ("2606:2800:220:1::1", True), ("127.0.0.1", False), ("169.254.169.254", False),
    ("10.1.2.3", False), ("::ffff:127.0.0.1", False), ("64:ff9b::7f00:1", False), ("64:ff9b:1::a00:1", False),
    ("2002:7f00:1::1", False), ("fe80::1%eth0", False), ("ff02::1", False),
])
def test_public_addresses(address, public):
    assert web.is_public_address(address) is public


def test_robots_is_respected_through_the_guarded_opener(site, monkeypatch):
    port, asked, handler = site
    monkeypatch.setenv("REB_ALLOW_PRIVATE_HOSTS", "1")
    crawl = web.crawl(f"http://127.0.0.1:{port}/", delay=0)
    assert len(crawl.pages) == 1 and crawl.skipped_by_robots == [f"http://127.0.0.1:{port}/private"]
    handler.robots = (403, b"")
    assert web.crawl(f"http://127.0.0.1:{port}/", delay=0).pages == []  # forbidden robots.txt: stay out
    handler.robots = (404, b"")
    assert len(web.crawl(f"http://127.0.0.1:{port}/", delay=0).pages) == 2


def test_a_proxy_is_never_used_silently(site, monkeypatch):
    port, asked, _ = site
    monkeypatch.setenv("http_proxy", f"http://127.0.0.1:{port}")
    with pytest.raises(RebError) as err:
        web.crawl("http://shop.invalid/", delay=0)
    assert err.value.code == "proxy_in_use" and "REB_ALLOW_PROXY=1" in str(err.value) and asked == []
    monkeypatch.setenv("REB_ALLOW_PROXY", "1")
    crawl = web.crawl("http://shop.invalid/", max_pages=1, delay=0)
    assert len(crawl.pages) == 1 and "http://shop.invalid/" in asked
    with pytest.raises(RebError) as err:
        web.crawl("http://127.0.0.2/", delay=0)
    assert err.value.code == "private_host"
