#!/usr/bin/env python3
"""
extract_contacts.py - find PUBLIC e-mail addresses and phone numbers on the
website of a Croatian club, association or federation (klub, udruga, savez).

Part of the hr-club-contacts agent skill by auratis. MIT licence.

Standard library only, Python 3.9+. Optional PDF support uses `pdftotext`
(poppler) or the `pypdf` package when either is available.

Usage:
    python3 extract_contacts.py https://www.klub.hr
    python3 extract_contacts.py https://www.klub.hr https://udruga.hr --csv
    python3 extract_contacts.py --file urls.txt --max-pages 3 --delay 2

Exit codes:
    0  at least one e-mail or phone found
    1  pages were read but no contacts were found
    2  bad command-line usage
    3  no page could be fetched (network error, HTTP error, robots.txt disallow)

The script only reads publicly reachable pages. It respects robots.txt, waits
between requests, never logs in and never tries to get around CAPTCHAs or
other access controls.
"""

import argparse
import csv
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Dict, List, Optional, Tuple

__version__ = "1.0.0"

USER_AGENT = "Mozilla/5.0 (compatible; hr-club-contacts/%s)" % __version__
ROBOTS_AGENT = "hr-club-contacts"
MAX_BYTES = 5 * 1024 * 1024

# Sub-pages that usually hold contact details, best first.
CONTACT_KEYWORDS = [
    "kontakt", "contact", "impressum", "o-nama", "onama", "o nama",
    "o-klubu", "o klubu", "about", "udruga", "uprava", "tajnik", "info",
]
PDF_KEYWORDS = [
    "raspis", "propozicij", "pozivnic", "natjecanj", "turnir", "kontakt",
    "bilten", "glasilo", "kalendar",
]
SKIP_EXT = re.compile(
    r"\.(jpe?g|png|gif|webp|svg|ico|mp4|mp3|zip|rar|docx?|xlsx?|pptx?|css|js)(\?|$)",
    re.I,
)

# --------------------------------------------------------------------------
# E-mail decoding
# --------------------------------------------------------------------------

_AT = (
    r"(?:\s*[\[\(\{<]\s*(?:at|et|@|majmun|monkey)\s*[\]\)\}>]\s*"
    r"|\s+(?:at|et)\s+|\s*@\s*)"
)
_DOT = (
    r"(?:\s*[\[\(\{<]\s*(?:dot|to[čc]ka|\.)\s*[\]\)\}>]\s*"
    r"|\s+(?:dot|to[čc]ka)\s+|\.)"
)
EMAIL_RE = re.compile(
    r"(?<![\w.%+-])([a-z0-9][a-z0-9._%+-]*)" + _AT +
    r"([a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:" + _DOT +
    r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*" + _DOT + r"[a-z]{2,10})(?![a-z0-9-])",
    re.I,
)
_DOT_SPLIT = re.compile(_DOT, re.I)
PLAIN_EMAIL_RE = re.compile(r"^[a-z0-9][a-z0-9._%+-]*@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,10}$")

BAD_EMAIL_DOMAINS = (
    "example.com", "example.org", "domain.com", "email.com", "sentry.io",
    "wixpress.com", "sentry-next.wixpress.com", "yourdomain.com", "mysite.com",
)
BAD_EMAIL_TLDS = (
    "png", "jpg", "jpeg", "gif", "webp", "svg", "js", "css", "php", "html", "htm",
)


def cf_decode(hex_string: str) -> Optional[str]:
    """Decode a Cloudflare 'email protection' hex string (data-cfemail)."""
    try:
        data = bytes.fromhex(hex_string.strip())
    except ValueError:
        return None
    if len(data) < 2:
        return None
    key = data[0]
    try:
        return bytes(b ^ key for b in data[1:]).decode("utf-8")
    except UnicodeDecodeError:
        return None


def clean_email(value: str) -> Optional[str]:
    value = urllib.parse.unquote(html.unescape(value)).strip().strip(".,;:<>()[]{}'\"")
    value = value.split("?", 1)[0].lower()
    if not PLAIN_EMAIL_RE.match(value):
        return None
    local, domain = value.rsplit("@", 1)
    if domain in BAD_EMAIL_DOMAINS or domain.rsplit(".", 1)[-1] in BAD_EMAIL_TLDS:
        return None
    if re.search(r"@\d+x\.", value) or local.endswith("-") or ".." in value:
        return None
    return value


GENERIC_LOCALS = (
    "info", "kontakt", "contact", "ured", "office", "tajnik", "tajnica",
    "tajnistvo", "klub", "udruga", "savez", "admin", "mail", "email", "press",
    "marketing", "prodaja", "ulaznice", "skola", "akademija", "predsjednik",
    "uprava", "sekretar", "racunovodstvo", "natjecanja", "turnir", "prijave",
)


def email_kind(email: str) -> str:
    """'generic' for role/organisation inboxes, 'named' for addresses that
    look like a person's name (ime.prezime@...). Prefer generic ones."""
    local, domain = email.split("@", 1)
    if any(g in local for g in GENERIC_LOCALS) or domain.split(".")[0] in local:
        return "generic"
    if re.match(r"^[a-z]{2,}[._-][a-z]{2,}$", local):
        return "named"
    return "generic"


def deobfuscate_emails(text: str) -> List[str]:
    """Find e-mails in free text, including '[at]', '(dot)', ' at ', '(et)',
    '[točka]' style obfuscation and HTML entities."""
    text = html.unescape(text)
    found = []
    for m in EMAIL_RE.finditer(text):
        local, domain = m.group(1), m.group(2)
        domain = ".".join(p for p in _DOT_SPLIT.split(domain) if p)
        email = clean_email(local + "@" + domain)
        if email and email not in found:
            found.append(email)
    return found


def emails_from_html(raw: str) -> List[Tuple[str, str]]:
    """Return (email, method) pairs from raw HTML: mailto, Cloudflare,
    JS string concatenation and CSS-reversed text."""
    out = []  # type: List[Tuple[str, str]]

    for m in re.finditer(r'data-cfemail\s*=\s*["\']([0-9a-fA-F]+)["\']', raw):
        e = clean_email(cf_decode(m.group(1)) or "")
        if e:
            out.append((e, "cloudflare"))
    for m in re.finditer(r"/cdn-cgi/l/email-protection#([0-9a-fA-F]+)", raw):
        e = clean_email(cf_decode(m.group(1)) or "")
        if e:
            out.append((e, "cloudflare"))

    for m in re.finditer(r'mailto:([^"\'\s>]+)', raw, re.I):
        target = urllib.parse.unquote(html.unescape(m.group(1)))
        for part in re.split(r"[,;]", target.split("?", 1)[0]):
            for e in deobfuscate_emails(part) or ([clean_email(part)] if clean_email(part) else []):
                out.append((e, "mailto"))

    # 'info' + '@' + 'klub.hr'  ->  info@klub.hr
    for script in re.findall(r"<script[^>]*>(.*?)</script>", raw, re.I | re.S):
        joined = re.sub(r"[\"']\s*\+\s*[\"']", "", script)
        if joined != script:
            for e in deobfuscate_emails(joined):
                out.append((e, "javascript"))

    # <span style="direction: rtl; unicode-bidi: bidi-override">rh.bulk@ofni</span>
    for m in re.finditer(
        r"<(\w+)[^>]*direction\s*:\s*rtl[^>]*>([^<]{5,100})</\1>", raw, re.I
    ):
        for e in deobfuscate_emails(m.group(2)[::-1]):
            out.append((e, "reversed"))
    return out


# --------------------------------------------------------------------------
# Croatian phone numbers
# --------------------------------------------------------------------------

MOBILE_PREFIXES = ("91", "92", "95", "97", "98", "99")
AREA_CODES = (
    "20", "21", "22", "23", "31", "32", "33", "34", "35", "40", "42", "43",
    "44", "47", "48", "49", "51", "52", "53",
)
DATE_RE = re.compile(r"^\s*\d{1,2}\s*[./]\s*\d{1,2}\s*[./]\s*(\d{4}|\d{2})\.?\s*$")
YEAR_RANGE_RE = re.compile(r"^\s*(19|20)\d{2}\s*[-/–]\s*((19|20)?\d{2})\s*$")
PHONE_CANDIDATE_RE = re.compile(
    r"(?<![\w+])(?:\+|00)?\(?\d[\d\s./()\-–]{5,40}\d(?![\w])"
)


def normalize_phone(raw: str) -> Optional[str]:
    """Normalise a Croatian phone number to +385 format.

    Accepts e.g. '091/234-5678', '+385 (0)1 234 5678', '00385 21 123 456',
    '385 91 234 5678', '01 4567 890'. Returns None for anything that is not a
    plausible Croatian mobile or landline number (dates, OIB, IBAN, postal
    codes, years ...)."""
    if not raw:
        return None
    s = raw.strip()
    if re.search(r"HR\d{2}", s, re.I):  # IBAN
        return None
    if DATE_RE.match(s) or YEAR_RANGE_RE.match(s):
        return None
    if re.search(r"\d{1,2}\.\d{1,2}\.\d{2,4}", s):  # embedded date
        return None
    s = s.replace("(0)", "")
    digits = re.sub(r"\D", "", s)
    if s.startswith("+"):
        if not digits.startswith("385"):
            return None
        national = digits[3:]
    elif digits.startswith("00385"):
        national = digits[5:]
    elif re.match(r"^385[\s./-]", s) and len(digits) in (11, 12):
        national = digits[3:]
    elif digits.startswith("0") and not digits.startswith("00"):
        national = digits[1:]
    else:
        return None
    national = national.lstrip("0") if national.startswith("0") else national

    if national[:2] in MOBILE_PREFIXES:
        if len(national) not in (8, 9):
            return None
        rest = national[2:]
        return "+385 %s %s %s" % (national[:2], rest[:3], rest[3:])
    if national.startswith("1"):
        rest = national[1:]
        if len(rest) not in (6, 7):
            return None
        return "+385 1 %s %s" % (rest[:3], rest[3:])
    if national[:2] in AREA_CODES:
        rest = national[2:]
        if len(rest) not in (6, 7):
            return None
        return "+385 %s %s %s" % (national[:2], rest[:3], rest[3:])
    return None


def phone_type(normalized: str) -> str:
    return "mobile" if normalized[5:7] in MOBILE_PREFIXES else "landline"


def phones_from_text(text: str) -> List[Tuple[str, str]]:
    """Return (normalized, raw) pairs found in visible text."""
    out = []  # type: List[Tuple[str, str]]
    for m in PHONE_CANDIDATE_RE.finditer(text):
        cand = m.group(0).strip()
        n = normalize_phone(cand)
        if n:
            out.append((n, cand))
            continue
        # Several numbers separated only by spaces: try token windows.
        tokens = cand.split()
        i = 0
        while i < len(tokens):
            for j in range(len(tokens), i, -1):
                piece = " ".join(tokens[i:j])
                n = normalize_phone(piece)
                if n:
                    out.append((n, piece))
                    i = j - 1
                    break
            i += 1
    return out


# --------------------------------------------------------------------------
# HTML parsing
# --------------------------------------------------------------------------

BLOCK_TAGS = {
    "p", "div", "br", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5",
    "h6", "section", "footer", "header", "address", "table", "ul", "ol",
}


class PageParser(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.title = ""
        self.links = []  # type: List[Tuple[str, str]]
        self.tel_links = []  # type: List[str]
        self.text_parts = []  # type: List[str]
        self._skip = 0
        self._in_title = False
        self._title_done = False
        self._svg = 0
        self._href = None  # type: Optional[str]
        self._anchor_text = []  # type: List[str]

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "template"):
            self._skip += 1
        elif tag == "svg":
            self._svg += 1
        elif tag == "title":
            self._in_title = not self._title_done and not self._svg
        elif tag == "a":
            href = (a.get("href") or "").strip()
            if href.lower().startswith("tel:"):
                self.tel_links.append(urllib.parse.unquote(href[4:]))
            self._href = href
            self._anchor_text = []
        # separate text of adjacent elements: <span>091 ...</span><span>email</span>
        self.text_parts.append("\n" if tag in BLOCK_TAGS else " ")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template") and self._skip:
            self._skip -= 1
        elif tag == "svg" and self._svg:
            self._svg -= 1
        elif tag == "title":
            if self._in_title:
                self._title_done = True
            self._in_title = False
        elif tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join(self._anchor_text).strip()))
            self._href = None
        self.text_parts.append("\n" if tag in BLOCK_TAGS else " ")

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_title:
            self.title += data
            return
        if self._href is not None:
            self._anchor_text.append(data)
        self.text_parts.append(data)

    @property
    def text(self) -> str:
        return re.sub(r"[ \t\xa0]+", " ", "".join(self.text_parts))


# --------------------------------------------------------------------------
# Fetching (polite)
# --------------------------------------------------------------------------


class Fetcher:
    def __init__(self, delay: float = 1.0, timeout: float = 15.0, verbose: bool = False):
        self.delay = delay
        self.timeout = timeout
        self.verbose = verbose
        self._last = 0.0
        self._robots = {}  # type: Dict[str, List[str]]

    def _wait(self):
        gap = time.time() - self._last
        if gap < self.delay:
            time.sleep(self.delay - gap)
        self._last = time.time()

    def _raw_get(self, url: str) -> Tuple[bytes, str, str]:
        self._wait()
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,application/pdf;q=0.9,*/*;q=0.5",
                "Accept-Language": "hr,en;q=0.7",
            },
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            body = resp.read(MAX_BYTES + 1)[:MAX_BYTES]
            return body, resp.headers.get("Content-Type", ""), resp.geturl()

    def allowed(self, url: str) -> bool:
        """Minimal robots.txt check (User-agent * and hr-club-contacts)."""
        p = urllib.parse.urlsplit(url)
        base = "%s://%s" % (p.scheme, p.netloc)
        if base not in self._robots:
            rules = []  # type: List[str]
            try:
                body, _, _ = self._raw_get(base + "/robots.txt")
                rules = parse_robots(body.decode("utf-8", "replace"), ROBOTS_AGENT)
            except Exception:
                rules = []  # no robots.txt -> allowed
            self._robots[base] = rules
        path = p.path or "/"
        if p.query:
            path += "?" + p.query
        return robots_allows(self._robots[base], path)

    def get(self, url: str) -> Tuple[bytes, str, str]:
        if not self.allowed(url):
            raise PermissionError("disallowed by robots.txt")
        if self.verbose:
            print("fetch %s" % url, file=sys.stderr)
        return self._raw_get(url)


def parse_robots(text: str, agent: str) -> List[str]:
    """Return a list of 'A:/path' / 'D:/path' rules for our agent (or *)."""
    groups = {}  # type: Dict[str, List[str]]
    current = []  # type: List[str]
    last_was_agent = False
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, val = [x.strip() for x in line.split(":", 1)]
        key = key.lower()
        if key == "user-agent":
            if not last_was_agent:
                current = []
            groups.setdefault(val.lower(), current)
            groups[val.lower()] = current
            last_was_agent = True
        elif key in ("allow", "disallow"):
            last_was_agent = False
            if val or key == "allow":
                current.append(("A:" if key == "allow" else "D:") + val)
        else:
            last_was_agent = False
    return groups.get(agent.lower(), groups.get("*", []))


def robots_allows(rules: List[str], path: str) -> bool:
    best_len, allowed = -1, True
    for rule in rules:
        kind, pat = rule[:2], rule[2:]
        if not pat:
            continue
        regex = "^" + re.escape(pat).replace(r"\*", ".*")
        if regex.endswith(r"\$"):
            regex = regex[:-2] + "$"
        if re.match(regex, path) and len(pat) > best_len:
            best_len, allowed = len(pat), kind == "A:"
    return allowed


def decode_body(body: bytes, content_type: str) -> str:
    m = re.search(r"charset=([\w-]+)", content_type, re.I)
    enc = m.group(1) if m else None
    if not enc:
        m = re.search(rb'<meta[^>]+charset=["\']?([\w-]+)', body[:4096], re.I)
        enc = m.group(1).decode("ascii", "ignore") if m else None
    for e in filter(None, [enc, "utf-8", "cp1250"]):
        try:
            return body.decode(e)
        except (LookupError, UnicodeDecodeError):
            continue
    return body.decode("utf-8", "replace")


def pdf_to_text(body: bytes) -> Optional[str]:
    """Extract PDF text with pdftotext or pypdf; None if neither available."""
    exe = shutil.which("pdftotext")
    if exe:
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(body)
            f.flush()
            try:
                res = subprocess.run(
                    [exe, "-layout", "-q", f.name, "-"], capture_output=True, timeout=60
                )
                return res.stdout.decode("utf-8", "replace")
            except Exception:
                return None
    try:
        import io
        from pypdf import PdfReader  # type: ignore
    except ImportError:
        return None
    try:
        reader = PdfReader(io.BytesIO(body))
        return "\n".join((page.extract_text() or "") for page in reader.pages[:30])
    except Exception:
        return None


def pdf_available() -> bool:
    if shutil.which("pdftotext"):
        return True
    try:
        import pypdf  # type: ignore  # noqa: F401
        return True
    except ImportError:
        return False


# --------------------------------------------------------------------------
# Crawl one site
# --------------------------------------------------------------------------


def same_site(a: str, b: str) -> bool:
    ha = urllib.parse.urlsplit(a).netloc.lower().split(":")[0]
    hb = urllib.parse.urlsplit(b).netloc.lower().split(":")[0]
    strip = lambda h: h[4:] if h.startswith("www.") else h  # noqa: E731
    return strip(ha) == strip(hb)


def score_link(href: str, text: str, keywords: List[str]) -> int:
    hay = (urllib.parse.unquote(href) + " " + text).lower()
    for i, kw in enumerate(keywords):
        if kw in hay:
            return len(keywords) - i
    return 0


class Result:
    def __init__(self, source_url: str):
        self.source_url = source_url
        self.page_title = ""
        self.emails = {}  # type: Dict[str, Dict]
        self.phones = {}  # type: Dict[str, Dict]
        self.social = []  # type: List[str]
        self.pages = []  # type: List[Dict]
        self.errors = []  # type: List[str]

    def add_email(self, email: str, page: str, method: str):
        entry = self.emails.setdefault(
            email, {"value": email, "kind": email_kind(email), "found_on": [], "methods": []}
        )
        if page not in entry["found_on"]:
            entry["found_on"].append(page)
        if method not in entry["methods"]:
            entry["methods"].append(method)

    def add_phone(self, normalized: str, raw: str, page: str):
        entry = self.phones.setdefault(
            normalized,
            {"value": normalized, "type": phone_type(normalized), "raw": raw, "found_on": []},
        )
        if page not in entry["found_on"]:
            entry["found_on"].append(page)

    def as_dict(self) -> Dict:
        return {
            "source_url": self.source_url,
            "page_title": self.page_title,
            "emails": list(self.emails.values()),
            "phones": list(self.phones.values()),
            "social": self.social,
            "pages_scanned": self.pages,
            "errors": self.errors,
        }


def scan_html(res: Result, url: str, raw: str) -> PageParser:
    parser = PageParser()
    try:
        parser.feed(raw)
        parser.close()
    except Exception as exc:  # malformed HTML: still try regexes
        res.errors.append("%s: parse warning: %s" % (url, exc))
    for email, method in emails_from_html(raw):
        res.add_email(email, url, method)
    for email in deobfuscate_emails(parser.text):
        res.add_email(email, url, "text")
    for tel in parser.tel_links:
        n = normalize_phone(tel)
        if n:
            res.add_phone(n, tel.strip(), url)
    for n, rawp in phones_from_text(parser.text):
        res.add_phone(n, rawp, url)
    for href, _ in parser.links:
        if re.search(r"(facebook|instagram)\.com/(?!sharer|share|dialog|tr\?|plugins)", href, re.I):
            clean = href.split("?", 1)[0].rstrip("/")
            if clean not in res.social:
                res.social.append(clean)
    return parser


def scan_pdf(res: Result, url: str, body: bytes) -> bool:
    text = pdf_to_text(body)
    if text is None:
        return False
    for email in deobfuscate_emails(text):
        res.add_email(email, url, "pdf")
    for n, rawp in phones_from_text(text):
        res.add_phone(n, rawp, url)
    return True


def crawl(start_url: str, fetcher: Fetcher, max_pages: int = 5, max_pdfs: int = 2,
          use_pdf: bool = True) -> Result:
    if not re.match(r"^https?://", start_url, re.I):
        start_url = "https://" + start_url
    res = Result(start_url)
    queue = [start_url]
    seen = set()
    pdf_queue = []  # type: List[str]
    can_pdf = use_pdf and pdf_available()
    site_roots = [start_url]  # grows if the start page redirects to another host

    while queue and len([p for p in res.pages if p["kind"] == "html"]) < max_pages:
        url = queue.pop(0)
        key = url.split("#", 1)[0].rstrip("/")
        if key in seen:
            continue
        seen.add(key)
        try:
            body, ctype, final = fetcher.get(url)
        except PermissionError as exc:
            res.errors.append("%s: %s" % (url, exc))
            res.pages.append({"url": url, "kind": "html", "status": "robots-disallowed"})
            continue
        except urllib.error.HTTPError as exc:
            res.errors.append("%s: HTTP %s" % (url, exc.code))
            res.pages.append({"url": url, "kind": "html", "status": "http-%s" % exc.code})
            continue
        except Exception as exc:
            res.errors.append("%s: %s" % (url, getattr(exc, "reason", exc)))
            res.pages.append({"url": url, "kind": "html", "status": "error"})
            continue

        if "pdf" in ctype.lower() or url.lower().endswith(".pdf"):
            ok = can_pdf and scan_pdf(res, final, body)
            res.pages.append({"url": final, "kind": "pdf",
                              "status": "ok" if ok else "skipped-no-pdf-extractor"})
            continue

        raw = decode_body(body, ctype)
        parser = scan_html(res, final, raw)
        title = html.unescape(parser.title).strip()
        res.pages.append({"url": final, "kind": "html", "status": "ok", "title": title})
        if not res.page_title:
            res.page_title = title
        if not any(same_site(final, r) for r in site_roots):
            site_roots.append(final)

        candidates = []
        for href, text in parser.links:
            if not href or href.startswith(("mailto:", "tel:", "javascript:", "#")):
                continue
            absu = urllib.parse.urljoin(final, href).split("#", 1)[0]
            if not any(same_site(absu, r) for r in site_roots):
                continue
            if absu.lower().split("?", 1)[0].endswith(".pdf"):
                if score_link(absu, text, PDF_KEYWORDS + CONTACT_KEYWORDS):
                    pdf_queue.append(absu)
                continue
            if SKIP_EXT.search(absu):
                continue
            s = score_link(absu, text, CONTACT_KEYWORDS)
            if s:
                candidates.append((s, absu))
        for _, absu in sorted(candidates, key=lambda x: -x[0]):
            if absu.rstrip("/") not in seen and absu not in queue:
                queue.append(absu)

    if use_pdf:
        for pdf_url in list(dict.fromkeys(pdf_queue))[:max_pdfs]:
            if not can_pdf:
                res.pages.append({"url": pdf_url, "kind": "pdf",
                                  "status": "skipped-no-pdf-extractor"})
                continue
            try:
                body, _, final = fetcher.get(pdf_url)
                scan_pdf(res, final, body)
                res.pages.append({"url": final, "kind": "pdf", "status": "ok"})
            except Exception as exc:
                res.errors.append("%s: %s" % (pdf_url, exc))
                res.pages.append({"url": pdf_url, "kind": "pdf", "status": "error"})
    return res


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def write_csv(results: List[Result], stream) -> None:
    w = csv.writer(stream)
    w.writerow(["source_url", "page_title", "type", "value", "found_on"])
    for r in results:
        for e in r.emails.values():
            w.writerow([r.source_url, r.page_title, "email_" + e["kind"], e["value"], " ".join(e["found_on"])])
        for p in r.phones.values():
            w.writerow([r.source_url, r.page_title, "phone_" + p["type"], p["value"],
                        " ".join(p["found_on"])])
        if not r.emails and not r.phones:
            w.writerow([r.source_url, r.page_title, "none", "", ""])


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        description="Find public e-mails and phone numbers of Croatian clubs and associations."
    )
    ap.add_argument("urls", nargs="*", help="club website(s) or a direct PDF link")
    ap.add_argument("--file", help="text file with one URL per line")
    ap.add_argument("--csv", action="store_true", help="CSV output instead of JSON")
    ap.add_argument("--max-pages", type=int, default=5, help="HTML pages per site (default 5)")
    ap.add_argument("--max-pdfs", type=int, default=2, help="linked PDFs per site (default 2)")
    ap.add_argument("--no-pdf", action="store_true", help="do not read linked PDFs")
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between requests (default 1)")
    ap.add_argument("--timeout", type=float, default=15.0, help="request timeout in seconds")
    ap.add_argument("-v", "--verbose", action="store_true", help="log fetched URLs to stderr")
    ap.add_argument("--version", action="version", version=__version__)
    args = ap.parse_args(argv)

    urls = list(args.urls)
    if args.file:
        try:
            with open(args.file, encoding="utf-8") as f:
                urls += [l.strip() for l in f if l.strip() and not l.startswith("#")]
        except OSError as exc:
            print("error: cannot read %s: %s" % (args.file, exc), file=sys.stderr)
            return 2
    if not urls:
        ap.print_usage(sys.stderr)
        print("error: give at least one URL", file=sys.stderr)
        return 2

    fetcher = Fetcher(delay=max(args.delay, 0.0), timeout=args.timeout, verbose=args.verbose)
    results = [
        crawl(u, fetcher, max(args.max_pages, 1), max(args.max_pdfs, 0), not args.no_pdf)
        for u in urls
    ]

    if args.csv:
        write_csv(results, sys.stdout)
    else:
        payload = [r.as_dict() for r in results]
        json.dump(payload[0] if len(payload) == 1 else payload, sys.stdout,
                  ensure_ascii=False, indent=2)
        sys.stdout.write("\n")

    for r in results:
        for err in r.errors:
            print("warning: %s" % err, file=sys.stderr)

    if not any(p["status"] == "ok" for r in results for p in r.pages):
        return 3
    if not any(r.emails or r.phones for r in results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
