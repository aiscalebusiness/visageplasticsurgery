"""Refresh the authorised static rebuild without changing the source site's design."""

import concurrent.futures
import hashlib
import html
import json
import re
import threading
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlencode, urljoin, urlsplit, urlunsplit
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

ORIGIN = "https://www.visageplasticsurgery.co.nz"
ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
CACHE = ROOT / ".mirror-cache"
NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
THREAD = threading.local()
URL_PATTERN = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)", re.I)
ASSET_SUFFIXES = {
    ".css", ".js", ".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg",
    ".ico", ".woff", ".woff2", ".ttf", ".eot", ".pdf", ".mp4", ".avif",
    ".mp3", ".wav", ".mov", ".webm", ".ogg",
    ".doc", ".docx", ".xls", ".xlsx", ".zip",
}
assets = set()
failures = []
redirects = {}


def session():
    if not hasattr(THREAD, "session"):
        THREAD.session = requests.Session()
        THREAD.session.headers["User-Agent"] = "Visage-authorised-rebuild/1.0"
    return THREAD.session


def fetch(url):
    for attempt in range(3):
        try:
            response = session().get(url, timeout=60)
            response.raise_for_status()
            return response
        except requests.RequestException:
            if attempt == 2:
                raise


def same_site(url):
    return urlsplit(url).netloc in {
        "www.visageplasticsurgery.co.nz", "visageplasticsurgery.co.nz",
    }


def clean_url(url):
    parsed = urlsplit(url)
    if same_site(url):
        query = urlencode([
            (key, value) for key, value in parse_qsl(parsed.query, keep_blank_values=True)
            if key not in {"ao_noptimize", "et_blog"}
        ])
        return urlunsplit(("https", "www.visageplasticsurgery.co.nz", parsed.path, query, ""))
    return urlunsplit((*parsed[:4], ""))


def asset_path(url):
    parsed = urlsplit(url)
    path = unquote(parsed.path)
    if same_site(url):
        return path
    digest = hashlib.sha256(url.encode()).hexdigest()[:12]
    name = Path(path).name or "asset"
    if "." not in name:
        name += ".css" if "fonts.googleapis.com" in parsed.netloc else ".bin"
    return f"/assets/external/{parsed.netloc}/{digest}-{name}"


def local_asset(value, base):
    value = value.strip()
    if not value or value.startswith(("data:", "#", "blob:", "mailto:", "tel:")):
        return value
    url = clean_url(urljoin(base, value))
    if urlsplit(url).scheme not in {"http", "https"}:
        return value
    assets.add(url)
    return asset_path(url) + ("#" + urlsplit(value).fragment if urlsplit(value).fragment else "")


def rewrite_css(css, base):
    def replace(match):
        return f'url("{local_asset(match.group(2), base)}")'
    css = URL_PATTERN.sub(replace, css)
    return re.sub(
        r'@import\s+(["\'])(.*?)\1',
        lambda m: f'@import "{local_asset(m.group(2), base)}"',
        css,
    )


def is_page(url):
    parsed = urlsplit(url)
    return (
        same_site(url) and not parsed.query
        and not parsed.path.startswith(("/wp-", "/feed", "/comments", "/author/"))
        and not parsed.path.endswith(("/feed/", ".xml"))
        and Path(parsed.path).suffix.lower() not in ASSET_SUFFIXES
    )


def page_file(url):
    path = urlsplit(url).path.strip("/")
    return SITE / path / "index.html"


def get_page(url):
    cached = CACHE / (hashlib.sha256(url.encode()).hexdigest() + ".json")
    if cached.exists():
        result = json.loads(cached.read_text())
        if result.get("html", "").startswith("%PDF"):
            result = {"asset": result["url"]}
        return url, result
    try:
        response = fetch(url + ("&" if "?" in url else "?") + "ao_noptimize=1")
        if "text/html" not in response.headers.get("Content-Type", ""):
            result = {"asset": response.url.split("?")[0]}
        else:
            result = {
                "html": response.text,
                "url": response.url.split("?")[0],
            }
        cached.write_text(json.dumps(result))
        return url, result
    except requests.RequestException as error:
        return url, {"error": str(error)}


def rewrite_page(url, result):
    if "error" in result:
        failures.append({"url": url, "error": result["error"]})
        return set()
    if "asset" in result:
        target = local_asset(result["asset"], url)
        destination = page_file(url)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            '<!doctype html><html><head><meta name="robots" content="noindex">'
            f'<meta http-equiv="refresh" content="0;url={html.escape(target, quote=True)}">'
            f'</head><body><a href="{html.escape(target, quote=True)}">Open document</a></body></html>'
        )
        redirects[urlsplit(url).path] = target
        return set()
    if result["url"].rstrip("/") != url.rstrip("/"):
        redirects[urlsplit(url).path] = urlsplit(result["url"]).path
    soup = BeautifulSoup(result["html"], "html.parser")
    discovered = set()
    for script in list(soup.select("script")):
        src = script.get("src", "")
        text = script.string or ""
        if (
            (src and not same_site(urljoin(url, src)))
            or any(word in (src + text) for word in (
                "cleantalk", "ctPublic", "ct_input_name", "apbct", "googletagmanager",
                "dataLayer", "gtag(", "wpforms_settings", "/wpforms",
            ))
            or script.get("type") == "speculationrules"
        ):
            script.decompose()
        else:
            if src:
                script["src"] = local_asset(src, url)
            elif text:
                text = re.sub(r'"[^"]*nonce[^"]*"\s*:\s*"[^"]*"', '"static_export":true', text)
                text = text.replace(ORIGIN.replace("/", r"\/"), "").replace(ORIGIN, "")
                script.string = text
    for node in list(soup.select("link")):
        rel = node.get("rel", [])
        if any(x in rel for x in ("pingback", "preconnect", "dns-prefetch", "EditURI", "shortlink")):
            node.decompose()
        elif "stylesheet" in rel or "icon" in " ".join(rel) or node.get("as") in {"style", "font"}:
            node["href"] = local_asset(node["href"], url)
        elif "alternate" in rel or "https://api.w.org/" in rel:
            node.decompose()
    for node in list(soup.select("iframe")):
        if "googletagmanager" in node.get("src", ""):
            node.decompose()
    for node in soup.select("[style]"):
        node["style"] = rewrite_css(node["style"], url)
    for node in soup.select("style"):
        node.string = rewrite_css(node.get_text(), url)
    for node in soup.select("[src], [data-src], [data-bg], [poster]"):
        if node.name in {"script", "iframe"}:
            continue
        for attr in ("src", "data-src", "data-bg", "poster"):
            if node.get(attr):
                node[attr] = local_asset(node[attr], url)
    for node in soup.select("[srcset], [data-srcset]"):
        for attr in ("srcset", "data-srcset"):
            if node.get(attr) and not node[attr].startswith("data:"):
                candidates = []
                for item in node[attr].split(","):
                    parts = item.strip().split()
                    if parts:
                        candidates.append(" ".join([local_asset(parts[0], url), *parts[1:]]))
                node[attr] = ", ".join(candidates)
    for anchor in soup.select("a[href]"):
        href = anchor["href"]
        absolute = urljoin(url, href)
        fragment = urlsplit(absolute).fragment
        absolute = clean_url(absolute)
        parsed = urlsplit(absolute)._replace(fragment=fragment)
        if same_site(absolute):
            if Path(parsed.path).suffix.lower() in ASSET_SUFFIXES:
                anchor["href"] = local_asset(href, url)
            elif is_page(clean_url(absolute)):
                anchor["href"] = urlunsplit(("", "", parsed.path or "/", "", parsed.fragment))
                discovered.add(clean_url(absolute))
    for form in soup.select("form"):
        form["data-static-form"] = "true"
        form["action"] = "#"
        form.attrs.pop("data-token", None)
        form.attrs.pop("data-token-time", None)
        for field in list(form.select('input[type="hidden"], .apbct_special_field')):
            field.decompose()
    robots = soup.find("meta", attrs={"name": "robots"})
    if robots:
        robots["content"] = "noindex, nofollow"
    else:
        robots = soup.new_tag("meta", attrs={"name": "robots", "content": "noindex, nofollow"})
        soup.head.append(robots)
    runtime = soup.new_tag("script", src="/rebuild.js", defer="")
    soup.head.insert(0, runtime)
    destination = page_file(url)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(str(soup), encoding="utf-8")
    return discovered


def download_asset(url):
    destination = SITE / asset_path(url).lstrip("/")
    if destination.exists() and destination.stat().st_size and not urlsplit(url).path.endswith(".css"):
        return url, None, set()
    try:
        response = fetch(url)
        content = response.content
        nested = set()
        if "text/css" in response.headers.get("Content-Type", "") or urlsplit(url).path.endswith(".css"):
            before = set(assets)
            content = rewrite_css(response.text, url).encode()
            nested = assets - before
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
        return url, None, nested
    except requests.RequestException as error:
        return url, str(error), set()


def main():
    SITE.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    urls = {ORIGIN + "/"}
    sitemap_index = ElementTree.fromstring(fetch(ORIGIN + "/sitemap_index.xml").content)
    for location in sitemap_index.findall(".//sm:loc", NS):
        sitemap = ElementTree.fromstring(fetch(location.text).content)
        urls.update(node.text for node in sitemap.findall(".//sm:url/sm:loc", NS))
    seen = set()
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        while urls:
            batch = sorted(urls - seen)
            if not batch:
                break
            urls = set()
            for url, result in pool.map(get_page, batch):
                seen.add(url)
                urls.update(rewrite_page(url, result) - seen)
            print(f"Captured {len(seen)} pages; {len(urls - seen)} linked pages remaining", flush=True)
        downloaded = set()
        while assets - downloaded:
            batch = sorted(assets - downloaded)
            for url, error, nested in pool.map(download_asset, batch):
                downloaded.add(url)
                assets.update(nested)
                if error:
                    failures.append({"url": url, "error": error})
            print(f"Saved {len(downloaded)} assets; {len(assets - downloaded)} dependencies remaining", flush=True)
    manifest = {
        "source": ORIGIN,
        "pages": sorted({"/" + urlsplit(url).path.strip("/") + "/" if urlsplit(url).path.strip("/") else "/" for url in seen if page_file(url).exists()}),
        "assets": len(downloaded),
        "redirects": redirects,
        "failures": failures,
    }
    (SITE / "site-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Finished: {len(manifest['pages'])} pages, {len(downloaded)} assets, {len(failures)} failures", flush=True)


if __name__ == "__main__":
    main()
