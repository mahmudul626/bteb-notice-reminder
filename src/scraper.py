import re
from urllib.parse import unquote, urljoin, urlparse
import requests
import urllib3
from bs4 import BeautifulSoup

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) "
        "Gecko/20100101 Firefox/128.0"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "image/avif,image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "en-US,en;q=0.9,bn;q=0.8",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}


def create_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(BROWSER_HEADERS)
    return session


def extract_title_from_url(full_url: str) -> str:
    """URL-এর স্লাগ থেকে র‍্যান্ডম আইডি বাদ দিয়ে পূর্ণাঙ্গ শিরোনাম বের করে"""
    path = unquote(urlparse(full_url).path).rstrip("/")
    slug = path.split("/")[-1]
    cleaned = re.sub(r"-[a-z0-9]{5,8}-[a-f0-9]{20,}$", "", slug, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned.replace("-", " ")).strip()


def fetch_notices(page_url: str, session: requests.Session | None = None) -> list[dict]:
    client = session or create_session()
    resp = client.get(page_url, timeout=30, verify=False)
    resp.raise_for_status()
    resp.encoding = resp.apparent_encoding or "utf-8"

    soup = BeautifulSoup(resp.text, "html.parser")
    notices = []
    seen_urls = set()
    seen_titles = set()

    container = soup.select_one("div.wrapper") or soup.select_one("div.container") or soup

    for link_tag in container.find_all("a", href=True):
        href = link_tag["href"].strip()
        if not href:
            continue

        full_url = urljoin(page_url, href)

        is_notice_detail = "/pages/notices/" in full_url and full_url.rstrip("/") != page_url.rstrip("/")
        is_direct_pdf = ".pdf" in full_url.lower()

        if not (is_notice_detail or is_direct_pdf):
            continue

        if full_url in seen_urls:
            continue

        # টেবিল রো থেকে শিরোনাম নেওয়া
        row_title = ""
        row = link_tag.find_parent("tr")
        if row:
            cells = [
                " ".join(td.get_text(" ", strip=True).split())
                for td in row.find_all(["td", "th"])
            ]
            candidates = [c for c in cells if c and c != "দেখুন" and not c.isdigit()]
            if candidates:
                row_title = max(candidates, key=len)

        slug_title = extract_title_from_url(full_url)

        # URL স্লাগে বাংলা শিরোনাম থাকলে এবং সেটি টেবিল টেক্সটের চেয়ে বড়/সম্পূর্ণ হলে সেটিকে প্রাধান্য দেওয়া
        if is_notice_detail and slug_title and len(slug_title) >= len(row_title):
            title = slug_title
        else:
            title = row_title or slug_title or " ".join(link_tag.get_text(" ", strip=True).split())

        title = re.sub(r"\s+", " ", title).strip()
        normalized_key = re.sub(r"[^\w\u0980-\u09FF]+", " ", title).strip().lower()

        if not title or normalized_key in seen_titles:
            continue

        seen_urls.add(full_url)
        seen_titles.add(normalized_key)
        notices.append({
            "id": normalized_key,
            "title": title,
            "url": full_url,
        })

    return notices
