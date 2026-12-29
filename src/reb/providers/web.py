"""Public website crawler (stdlib only).

- Same host only, robots.txt respected, a page limit and a polite delay.
- No logins, no forms, no captcha handling, no query-string crawling.
- Returns page text plus a technical footprint (CMS, analytics/pixels, chat,
  e-commerce platform) read from the HTML that any visitor receives.
"""

from __future__ import annotations

import http.client
import ipaddress
import os
import re
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from dataclasses import dataclass, field
from html.parser import HTMLParser

from ..domain.errors import RebError

USER_AGENT = "REB-desk-scan/0.2 (+https://github.com/samimeseik/reb)"
# Pages that describe the organization itself are visited before catalogue pages.
PRIORITY = re.compile(
    r"about|hakkimizda|hakkinda|kurumsal|corporate|company|who-we-are|من-نحن|عن|"
    r"franchise|bayilik|franchising|career|kariyer|jobs|insan-kaynaklari|human-resources|"
    r"team|ekibimiz|yonetim|management|board|organiz|teskilat|structure|"
    r"investor|yatirimci|report|rapor|annual|faaliyet|"
    r"contact|iletisim|location|lokasyon|subeler|branches|magazalar|stores|"
    r"history|tarihce|services|hizmetler|production|uretim|facilit|tesis|factory|fabrika",
    re.I,
)
SKIP_EXT = re.compile(r"\.(pdf|jpe?g|png|gif|webp|svg|zip|rar|mp4|mp3|docx?|xlsx?|pptx?|css|js|ico|xml|json)$", re.I)

FINGERPRINTS = {
    "connect.facebook.net": "Meta Pixel",
    "googletagmanager.com": "Google Tag Manager",
    "google-analytics.com": "Google Analytics",
    "analytics.tiktok.com": "TikTok Pixel",
    "snap.licdn.com": "LinkedIn Insight",
    "static.hotjar.com": "Hotjar",
    "clarity.ms": "Microsoft Clarity",
    "js.hs-scripts.com": "HubSpot",
    "widget.intercom.io": "Intercom",
    "embed.tawk.to": "Tawk.to chat",
    "cdn.shopify.com": "Shopify",
    "wixstatic.com": "Wix",
    "squarespace.com": "Squarespace",
    "js.stripe.com": "Stripe",
    "cdn.salla.network": "Salla",
    "zid.sa": "Zid",
    "ideasoft.com": "IdeaSoft",
    "myikas.com": "ikas",
    "ikas.com/": "ikas",
    "calendly.com": "Calendly",
    "wa.me": "WhatsApp click-to-chat",
    "api.whatsapp.com": "WhatsApp click-to-chat",
}


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.links: list[str] = []
        self.scripts: list[str] = []
        self.meta: dict[str, str] = {}
        self.title = ""
        self._skip = 0
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "noscript", "svg"):
            self._skip += 1
            if tag == "script" and a.get("src"):
                self.scripts.append(a["src"])
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "meta" and a.get("name") and a.get("content"):
            self.meta[a["name"].lower()] = a["content"]
        if tag == "title":
            self._in_title = True
        if tag in ("p", "div", "li", "h1", "h2", "h3", "h4", "br", "tr", "section", "td", "article"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self._skip:
            self._skip -= 1
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if not self._skip:
            self.parts.append(data)

    def text(self) -> str:
        raw = re.sub(r"[ \t]+", " ", "".join(self.parts))
        return "\n".join(line.strip() for line in raw.splitlines() if line.strip())


@dataclass
class Page:
    url: str
    title: str
    text: str
    generator: str | None
    scripts: list[str]
    links: list[str]


@dataclass
class Crawl:
    start: str
    pages: list[Page] = field(default_factory=list)
    skipped_by_robots: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    documents: list[str] = field(default_factory=list)  # report-like PDFs linked from the site
    js_rendered: list[str] = field(default_factory=list)  # pages whose content needs a browser


REPORT_PDF = re.compile(r"(annual|report|rapor|faaliyet|entegre|integrated|sustainab|surdurulebilir|financial|mali|"
                        r"budget|butce|activity|تقرير|presentation|sunum)[^/]*\.pdf$", re.I)


def _normalize(url: str) -> str:
    if not re.match(r"^https?://", url):
        url = "https://" + url
    parts = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc.lower(), parts.path or "/", "", ""))


# IPv6 ranges that carry an IPv4 address inside, which may be a private one: NAT64 and 6to4.
_TRANSLATED = [ipaddress.ip_network(n) for n in ("64:ff9b::/96", "64:ff9b:1::/48", "2002::/16")]


def is_public_address(address: str) -> bool:
    ip = ipaddress.ip_address(address.split("%")[0])
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    if ip.version == 6 and any(ip in network for network in _TRANSLATED):
        return False
    return ip.is_global and not ip.is_multicast


def _private_allowed() -> bool:
    return os.environ.get("REB_ALLOW_PRIVATE_HOSTS") == "1"


def _proxy_for(url: str) -> str | None:
    """The proxy this computer's settings name for the URL, if any."""
    parts = urllib.parse.urlsplit(url)
    proxies = urllib.request.getproxies()
    proxy = proxies.get(parts.scheme) or proxies.get("all")
    return proxy if proxy and not urllib.request.proxy_bypass(parts.netloc) else None


def check_public_host(url: str) -> None:
    """The crawler reads public websites only. A URL that resolves to a loopback, private,
    link-local or reserved address (an intranet, a cloud metadata endpoint) is refused,
    so an agent cannot be steered into reading internal services.
    Set REB_ALLOW_PRIVATE_HOSTS=1 to crawl a site on your own network on purpose."""
    if _private_allowed():
        return
    host = urllib.parse.urlsplit(url).hostname or ""
    proxied = _proxy_for(url) is not None
    if proxied and os.environ.get("REB_ALLOW_PROXY") != "1":
        raise RebError(
            "proxy_in_use",
            f"This computer reaches {host} through an HTTP proxy, so REB cannot check that the page comes from a "
            "public address. Set REB_ALLOW_PROXY=1 to crawl through the proxy anyway.",
        )
    try:
        addresses = {info[4][0] for info in socket.getaddrinfo(host, None)}
    except socket.gaierror as exc:
        if proxied:
            return  # behind many proxies only the proxy can resolve names
        raise RebError("host_unresolved", f"Cannot resolve {host!r}: {exc}.") from None
    for addr in addresses:
        if not is_public_address(addr):
            raise RebError(
                "private_host",
                f"{host} resolves to {addr}, which is not a public address. The crawler reads public "
                "websites only (set REB_ALLOW_PRIVATE_HOSTS=1 to crawl your own network on purpose).",
            )


class _PublicRedirects(urllib.request.HTTPRedirectHandler):
    """Check every redirect target too: a public page must not bounce the crawler inward."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlsplit(newurl).scheme not in ("http", "https"):
            raise RebError("private_host", f"Redirected to {newurl}; only http and https pages are read.")
        check_public_host(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _guarded_connection(address, *args, **kwargs):
    """Check the address actually connected to, before anything is sent. A DNS name can
    answer with a public address when checked and a private one a moment later."""
    sock = socket.create_connection(address, *args, **kwargs)
    peer = sock.getpeername()[0]
    if not _private_allowed() and not is_public_address(peer):
        sock.close()
        raise RebError("private_host", f"{address[0]} led to {peer}, which is not a public address.")
    return sock


class _GuardedHTTP(http.client.HTTPConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = _guarded_connection


class _GuardedHTTPS(http.client.HTTPSConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = _guarded_connection


class _GuardedHTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_GuardedHTTP, req)


class _GuardedHTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_GuardedHTTPS, req)


def _open(url: str, timeout: float, headers: dict[str, str] | None = None):
    """The only way this module reaches the network."""
    check_public_host(url)
    if _proxy_for(url):  # reached only with REB_ALLOW_PROXY=1 (or private hosts allowed)
        opener = urllib.request.build_opener(_PublicRedirects)
    else:
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), _PublicRedirects, _GuardedHTTPHandler, _GuardedHTTPSHandler)
    return opener.open(urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})}), timeout=timeout)


def _robots(start: str, timeout: float) -> urllib.robotparser.RobotFileParser | None:
    parts = urllib.parse.urlsplit(start)
    robots = urllib.robotparser.RobotFileParser()
    try:
        with _open(f"{parts.scheme}://{parts.netloc}/robots.txt", timeout) as resp:
            robots.parse(resp.read(500_000).decode("utf-8", errors="replace").splitlines())
    except urllib.error.HTTPError as err:
        if err.code in (401, 403):
            robots.disallow_all = True  # as the standard library's own reader does
            return robots
        return None
    except Exception:  # noqa: BLE001 — unreachable robots.txt: allow all, like browsers and most crawlers
        return None
    return robots


def _fetch(url: str, timeout: float) -> tuple[str, str]:
    with _open(url, timeout, {"Accept-Language": "ar,en;q=0.8,tr;q=0.6"}) as resp:
        ctype = resp.headers.get("Content-Type", "")
        if "html" not in ctype:
            raise ValueError(f"not HTML ({ctype})")
        charset = resp.headers.get_content_charset() or "utf-8"
        return resp.geturl(), resp.read(3_000_000).decode(charset, errors="replace")


def crawl(start_url: str, *, max_pages: int = 15, delay: float = 0.5, timeout: float = 20) -> Crawl:
    start = _normalize(start_url)
    check_public_host(start)
    host = urllib.parse.urlsplit(start).netloc
    robots = _robots(start, timeout)
    result = Crawl(start=start)
    priority: list[str] = []
    queue, seen = [start], {start}
    while (priority or queue) and len(result.pages) < max_pages:
        url = priority.pop(0) if priority else queue.pop(0)
        if robots is not None and not robots.can_fetch(USER_AGENT, url):
            result.skipped_by_robots.append(url)
            continue
        try:
            final, html = _fetch(url, timeout)
        except Exception as exc:  # noqa: BLE001 — every failure is reported, none is fatal
            result.errors.append(f"{url}: {exc}")
            continue
        parser = _Page()
        parser.feed(html)
        text = parser.text()
        if len(html) > 20_000 and len(text) < 1_500 and len(parser.scripts) >= 5:
            result.js_rendered.append(final)
        links = []
        for href in parser.links:
            absolute = _normalize(urllib.parse.urljoin(final, href.split("#")[0])) if not href.startswith(("mailto:", "tel:", "javascript:")) else href
            links.append(absolute)
            if absolute.lower().endswith(".pdf") and REPORT_PDF.search(urllib.parse.unquote(absolute)) \
                    and absolute not in result.documents:
                result.documents.append(absolute)
            if (absolute.startswith("http") and urllib.parse.urlsplit(absolute).netloc == host
                    and absolute not in seen and not SKIP_EXT.search(absolute)):
                seen.add(absolute)
                path = urllib.parse.urlsplit(absolute).path
                (priority if PRIORITY.search(urllib.parse.unquote(path)) else queue).append(absolute)
        result.pages.append(Page(final, parser.title.strip(), text, parser.meta.get("generator"),
                                 parser.scripts, links))
        time.sleep(delay)
    return result


def footprint(c: Crawl) -> dict[str, list[str]]:
    found: dict[str, set[str]] = {"cms": set(), "tools": set(), "external_hosts": set(), "contact_channels": set()}
    for page in c.pages:
        if page.generator:
            found["cms"].add(page.generator)
        for src in [*page.scripts, *page.links]:
            host = urllib.parse.urlsplit(src).netloc if src.startswith("http") else ""
            target = (host + urllib.parse.urlsplit(src).path) if host else ""
            for marker, name in FINGERPRINTS.items():
                # match against host (+path for host-less markers), never against page words
                if marker in (host if "/" not in marker else target):
                    found["tools"].add(name)
            if host and host != urllib.parse.urlsplit(c.start).netloc and src in page.scripts:
                found["external_hosts"].add(host)
            if src.startswith("mailto:"):
                found["contact_channels"].add("e-mail")
            if src.startswith("tel:"):
                found["contact_channels"].add("phone")
            if "wa.me" in src or "whatsapp" in src:
                found["contact_channels"].add("WhatsApp")
    return {k: sorted(v) for k, v in found.items()}


def mail_provider(domain: str) -> str | None:
    """MX lookup through `dig` when available (no extra dependency)."""
    if not shutil.which("dig"):
        return None
    try:
        out = subprocess.run(["dig", "+short", "MX", domain], capture_output=True, text=True, timeout=10).stdout.lower()
    except (OSError, subprocess.SubprocessError):
        return None
    for marker, name in [("google", "Google Workspace"), ("outlook", "Microsoft 365"), ("zoho", "Zoho Mail"),
                         ("yandex", "Yandex"),
                         ("pphosted", "Proofpoint (mail security gateway)"), ("ppe-hosted", "Proofpoint (mail security gateway)"),
                         ("mimecast", "Mimecast (mail security gateway)")]:
        if marker in out:
            return name
    hosts = [line.split()[-1].rstrip(".") for line in out.strip().splitlines() if line.strip()]
    if not hosts:
        return None
    return f"self-hosted ({hosts[0]})" if hosts[0].endswith(domain) else hosts[0]
