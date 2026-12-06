"""Mémoire du bot (state.json) : ce qui a déjà été vu, pour ne rien publier deux fois."""
import json
from datetime import date, timedelta
from pathlib import Path

KEEP_DAYS = 90  # on oublie les empreintes plus vieilles que ça
MAX_URLS = 500  # liens retenus par source (pages, RSS)


class State:
    def __init__(self, path: Path):
        self.path = path
        data = json.loads(path.read_text("utf-8")) if path.exists() else {}
        self.telegram = data.get("telegram", {})  # handle -> dernier id de message vu
        self.seen = data.get("seen", {})  # source -> liste des liens déjà vus
        self.fingerprints = data.get("fingerprints", {})  # empreinte -> date de publication

    def is_new_source(self, key: str) -> bool:
        return key not in self.telegram and key not in self.seen

    # --- doublons entre sources ---
    def already_published(self, fp: str) -> bool:
        return fp in self.fingerprints

    def remember(self, fp: str) -> None:
        self.fingerprints[fp] = date.today().isoformat()

    # --- pages et RSS ---
    def unseen(self, key: str, items):
        known = set(self.seen.get(key, []))
        return [i for i in items if i["id"] not in known]

    def mark_seen(self, key: str, items) -> None:
        ids = self.seen.get(key, []) + [i["id"] for i in items if i["id"] not in self.seen.get(key, [])]
        self.seen[key] = ids[-MAX_URLS:]

    def save(self) -> None:
        cutoff = (date.today() - timedelta(days=KEEP_DAYS)).isoformat()
        self.fingerprints = {k: v for k, v in self.fingerprints.items() if v >= cutoff}
        data = {"telegram": self.telegram, "seen": self.seen, "fingerprints": self.fingerprints}
        self.path.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), "utf-8")
