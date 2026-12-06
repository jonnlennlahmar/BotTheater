"""Lecture des sources. Chaque lecteur renvoie des annonces : dict(id, text, link, date)."""
import re
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urljoin

import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (BotTheater; +https://t.me)"}


# ---------- Telegram (compte lecteur, via Telethon) ----------
async def read_telegram(client, source: dict, last_id: int, limit: int = 50):
    """Messages plus récents que last_id. Si la source est nouvelle (last_id=0), on rejoint
    le groupe/la chaîne si besoin."""
    from telethon.tl.functions.channels import JoinChannelRequest
    from telethon.tl.types import User

    handle = str(source["handle"]).lstrip("@")
    if handle.lstrip("-").isdigit():
        # Groupe privé (sans @) : identifiant numérique, trouvé parmi tes discussions
        await client.get_dialogs()
        entity = await client.get_entity(int(handle))
        link_base = f"https://t.me/c/{str(entity.id)}"
    else:
        entity = await client.get_entity(handle)
        link_base = f"https://t.me/{handle}"
    if isinstance(entity, User):
        raise ValueError(f"{handle} est un compte personnel, pas une chaîne ni un groupe : impossible de lire ses publications")
    if last_id == 0 and not handle.lstrip("-").isdigit():
        try:
            await client(JoinChannelRequest(entity))
        except Exception as exc:  # déjà membre, ou chaîne publique lisible sans rejoindre
            print(f"  (rejoindre {handle} : {exc.__class__.__name__})")

    items, seen_albums = [], set()
    async for msg in client.iter_messages(entity, min_id=last_id, limit=limit):
        # Un album photo = plusieurs messages ; on n'en garde qu'un (celui qui a du texte)
        if msg.grouped_id:
            if not msg.message or msg.grouped_id in seen_albums:
                continue
            seen_albums.add(msg.grouped_id)
        items.append(
            {
                "id": msg.id,
                "text": msg.message or "",
                "link": f"{link_base}/{msg.id}",
                "date": msg.date.isoformat() if msg.date else None,
            }
        )
    items.sort(key=lambda i: i["id"])  # du plus ancien au plus récent
    return items


# ---------- Page web : nouveaux liens qui correspondent à un motif ----------
class _LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self._href, self._text = [], None, []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href, self._text = dict(attrs).get("href"), []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            # " ".join : chaque bloc HTML (date, titre, résumé) séparé par une espace
            self.links.append((self._href, " ".join(" ".join(self._text).split())))
            self._href = None


def _title_from_slug(url: str) -> str:
    slug = url.rstrip("/").rsplit("/", 1)[-1]
    slug = re.sub(r"[-_]+", " ", slug).strip()
    return slug[:1].upper() + slug[1:]


def read_page(source: dict):
    resp = requests.get(source["url"], headers=HEADERS, timeout=30)
    resp.raise_for_status()
    parser = _LinkParser()
    parser.feed(resp.text)
    pattern = re.compile(source["link_pattern"])

    items, seen = [], set()
    for href, text in parser.links:
        if not href or not pattern.search(href):
            continue
        url = urljoin(source["url"], href)
        if url in seen:
            continue
        seen.add(url)
        title = text if len(text) > 15 else _title_from_slug(url)
        items.append({"id": url, "text": title, "link": url, "date": None})
    return items


# ---------- Flux RSS (site, ou page Facebook via rss.app / FetchRSS) ----------
def _strip_html(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html or "")).split())


def read_rss(source: dict):
    import feedparser

    resp = requests.get(source["url"], headers=HEADERS, timeout=30)
    resp.raise_for_status()
    feed = feedparser.parse(resp.content)
    items = []
    for e in feed.entries:
        link = e.get("link") or ""
        uid = e.get("id") or link
        if not uid:
            continue
        title = e.get("title", "")
        summary = _strip_html(e.get("summary", ""))
        text = title if not summary or summary.startswith(title) else f"{title}\n{summary}"
        items.append({"id": uid, "text": text or summary, "link": link, "date": e.get("published")})
    items.reverse()  # les flux sont du plus récent au plus ancien
    return items
