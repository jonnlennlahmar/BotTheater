"""Une passe de BotTheater : lire les sources -> filtrer -> dédoublonner -> publier.

    python main.py                 # passe normale
    python main.py --dry-run       # affiche les messages au lieu de les envoyer
    python main.py --backfill 3    # nouvelle source : publie aussi ses 3 dernières annonces
"""
import argparse
import asyncio
import os
import sys
from pathlib import Path

import yaml

import filters
import publisher
import readers
from state import State

HERE = Path(__file__).parent


def load_env():
    try:
        from dotenv import load_dotenv

        load_dotenv(HERE / ".env")
    except ImportError:
        pass


def source_key(src: dict) -> str:
    return f"{src['type']}:{src.get('handle') or src.get('url')}"


async def run(args) -> int:
    load_env()
    config = yaml.safe_load((HERE / "sources.yaml").read_text("utf-8"))
    keywords = filters.compile_keywords(config.get("keywords", []))
    translate_to = config.get("translate_to") or ""
    state = State(HERE / "state.json")

    token, channel = os.getenv("BOT_TOKEN"), os.getenv("CHANNEL_ID")
    if not args.dry_run and not (token and channel):
        print("BOT_TOKEN et CHANNEL_ID manquent (fichier .env ou secrets GitHub).")
        return 2

    client = None
    if any(s["type"] == "telegram" for s in config["sources"]):
        if os.getenv("TG_API_ID") and os.getenv("TG_API_HASH") and os.getenv("TG_SESSION"):
            from telethon import TelegramClient
            from telethon.sessions import StringSession

            client = TelegramClient(
                StringSession(os.getenv("TG_SESSION")), int(os.getenv("TG_API_ID")), os.getenv("TG_API_HASH")
            )
            await client.connect()
            if not await client.is_user_authorized():
                print("Session Telegram invalide : relancer login.py.")
                await client.disconnect()
                client = None
        else:
            print("TG_API_ID / TG_API_HASH / TG_SESSION absents : sources Telegram ignorées.")

    published = errors = 0
    try:
        for src in config["sources"]:
            key = source_key(src)
            new_source = state.is_new_source(key)
            print(f"- {src['name']}" + ("  (nouvelle source)" if new_source else ""))
            try:
                if src["type"] == "telegram":
                    if client is None:
                        continue
                    last_id = state.telegram.get(key, 0)
                    limit = max(args.backfill, 1) if new_source else 50
                    items = await readers.read_telegram(client, src, last_id, limit)
                    if new_source:
                        state.telegram[key] = max([i["id"] for i in items], default=0)
                        candidates = items[-args.backfill:] if args.backfill else []
                    else:
                        candidates = items
                elif src["type"] in ("page", "rss"):
                    items = readers.read_page(src) if src["type"] == "page" else readers.read_rss(src)
                    candidates = state.unseen(key, items)
                    if new_source:
                        candidates = candidates[-args.backfill:] if args.backfill else []
                    state.mark_seen(key, items)
                else:
                    print(f"  type inconnu : {src['type']}")
                    continue

                print(f"  {len(items)} lus, {len(candidates)} nouveaux")
                for item in candidates:
                    if filters.is_relevant(item["text"], src, keywords):
                        fp = filters.fingerprint(item["text"])
                        if state.already_published(fp):
                            print(f"  doublon ignoré : {item['link']}")
                        else:
                            msg = publisher.format_message(src["name"], item, translate_to)
                            if args.dry_run:
                                print("  ---- message ----\n" + msg + "\n  -----------------")
                            else:
                                publisher.send(token, channel, msg)
                            state.remember(fp)
                            published += 1
                    if src["type"] == "telegram":
                        state.telegram[key] = max(state.telegram.get(key, 0), item["id"])
            except Exception as exc:  # une source en panne ne bloque pas les autres
                errors += 1
                print(f"  ERREUR : {exc.__class__.__name__}: {exc}")
    finally:
        if client:
            await client.disconnect()
        if not args.dry_run:
            state.save()

    print(f"Terminé : {published} annonce(s) {'affichée(s)' if args.dry_run else 'publiée(s)'}, {errors} erreur(s).")
    return 1 if errors == len(config["sources"]) else 0


def main():
    parser = argparse.ArgumentParser(description="BotTheater : une passe de surveillance")
    parser.add_argument("--dry-run", action="store_true", help="afficher sans envoyer ni enregistrer")
    parser.add_argument("--backfill", type=int, default=0, help="annonces récentes à publier pour une nouvelle source")
    sys.exit(asyncio.run(run(parser.parse_args())))


if __name__ == "__main__":
    main()
