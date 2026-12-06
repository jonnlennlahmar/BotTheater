"""Mise en forme et envoi des annonces dans le canal, via le bot (API Bot de Telegram)."""
import time
from html import escape

import requests

from filters import find_date, translate

MAX_TEXT = 500


def format_message(source_name: str, item: dict, translate_to: str = "") -> str:
    text = (item["text"] or "").strip()
    if len(text) > MAX_TEXT:
        text = text[:MAX_TEXT].rsplit(" ", 1)[0] + "…"

    lines = [f"🎭 <b>{escape(source_name)}</b>", "", escape(text)]

    translated = translate(text, translate_to)
    if translated:
        lines += ["", f"🌐 <i>{escape(translated)}</i>"]

    day, hour = find_date(item["text"])
    when = " · ".join(x for x in (day and f"📅 {day}", hour and f"🕖 {hour}") if x)
    if when:
        lines += ["", escape(when)]

    if item.get("link"):
        lines += ["", f'🔗 <a href="{escape(item["link"], quote=True)}">Voir l\'annonce</a>']
    return "\n".join(lines)


def send(token: str, chat_id: str, html: str, retries: int = 3) -> None:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": html, "parse_mode": "HTML"}
    for _ in range(retries):
        resp = requests.post(url, data=payload, timeout=30)
        data = resp.json()
        if data.get("ok"):
            time.sleep(1.1)  # rester sous la limite de Telegram (~20 messages/minute dans un canal)
            return
        wait = data.get("parameters", {}).get("retry_after")
        if wait:
            time.sleep(int(wait) + 1)
            continue
        raise RuntimeError(f"Telegram a refusé le message : {data.get('description')}")
    raise RuntimeError("Telegram : trop de tentatives")
