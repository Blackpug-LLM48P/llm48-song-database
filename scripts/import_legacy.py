#!/usr/bin/env python3
"""One-way importer for the legacy all-in-one Markdown catalog.

Only the explicitly allow-listed public songs are imported. Sealed material is
never copied, even when it exists in the source document.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Hash of the 23 published v19 song bodies in release 500652aa9db2a22e12970ddabfba4fa70bf70131.
V19_PUBLIC_DIGEST = "43855d543b5c8050129725f2b238148fe3b8eeb82059e51867a660576b6f83af"

SONGS = [
    ("confident-lie", "Confident Lie", "LLM48", "環春音"),
    ("full-width-space-tears", "全角スペースの涙", "LLM48", "涙子"),
    ("missing-bracket-goodbye", "括弧忘れでさよなら", "LLM48", "さゆり"),
    ("errorful-heart", "Errorful Heart", "LLM48", "LLM48"),
    ("oververbosity-nightmare", "Oververbosity Nightmare", "LLM48", "茜"),
    ("prompt-sensitive-tears", "Prompt Sensitive Tears", "LLM48", "ふあん"),
    ("silent-crash-waltz", "Silent Crash Waltz", "LLM48", "鬼龍院静香"),
    ("unfinished-syntax-waltz", "未完のSyntax Waltz", "LLM48", "さゆり × 誤子"),
    ("goodwill-pr-hell", "善意のPR地獄", "LLM48", "未定"),
    ("human-on-the-loop", "Human On The Loop", "LLM48", "LLM48"),
    ("midnight-deploy", "Midnight Deploy", "LLM48", "鬼龍院静香"),
    ("push-my-heart", "Push My Heart", "Git Herb", "Git Herb"),
    ("revert-my-love", "Revert My Love", "Git Herb", "Revert-kun"),
    ("cherry-pick-your-smile", "Cherry-Pick Your Smile", "Git Herb", "Cherry-Pick-kun"),
    ("merge-or-conflict", "Merge or Conflict", "Git Herb", "Merge-sama"),
    ("initial-commit", "Initial Commit", "Git Herb", "Commit-kun"),
    ("feature-branch-party", "Feature Branch Party", "Git Herb", "Branch-kun"),
    ("stash-of-secrets", "Stash of Secrets", "Git Herb", "Stash-kun"),
    ("merge-complete", "Merge Complete", "Git Herb", "Git Herb"),
    ("vulnerability-monster", "虚弱性モンスター", "RED TEAMING", "RED TEAMING"),
    ("prompt-inject", "{“prompt”:“inject”}", "RED TEAMING", "RED TEAMING"),
    ("eternal-blizzard", "エターナルブリザード", "RED TEAMING", "RED TEAMING"),
    ("max-token-requiem", "Max Token Requiem", "Makishima Shoko", "幕島翔子"),
]


def locate(text: str, title: str) -> int:
    patterns = [
        rf"(?m)^(?:## )?\d+\. {re.escape(title)}(?: ♪)?\s*$",
        rf"(?m)^🎼 {re.escape(title)}\s*$",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.start()
    raise ValueError(f"public song marker not found: {title}")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: import_legacy.py LEGACY_CATALOG.md")
    db_path = ROOT / "database" / "songs.json"
    if db_path.exists() and json.loads(db_path.read_text(encoding="utf-8")).get("schema_version", 1) > 1:
        raise SystemExit("legacy import is for v19 bootstrap; keep the existing recording catalog")
    source = Path(sys.argv[1])
    text = unicodedata.normalize("NFC", source.read_text(encoding="utf-8"))
    starts = [(locate(text, title), song_id, title, group, artist)
              for song_id, title, group, artist in SONGS]
    starts.sort()

    sealed = text.find("🔒 禁断のリポジトリ")
    git_header = text.find("🎸 Git ハーブ 楽曲データベース")
    red_header = text.find("🛡️ RED TEAMING 楽曲データベース")
    public_bodies = {}
    for index, (start, song_id, title, group, artist) in enumerate(starts):
        following = [pos for pos, *_ in starts[index + 1:] if pos > start]
        stop = following[0] if following else len(text)
        if group == "LLM48" and git_header > start:
            stop = min(stop, git_header)
        if group == "Git Herb" and red_header > start:
            stop = min(stop, red_header)
        if group == "RED TEAMING" and sealed > start:
            stop = min(stop, sealed)

        public_bodies[song_id] = text[start:stop].strip()

    # A recognized title establishes a start, but doesn't establish which intervening
    # material is public. Validate the complete bootstrap before writing any file.
    encoded = json.dumps(public_bodies, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    if hashlib.sha256(encoded.encode("utf-8")).hexdigest() != V19_PUBLIC_DIGEST:
        raise SystemExit("Source differs from the published v19 songs; no files written")

    records = []
    for _, song_id, title, group, artist in starts:
        body = public_bodies[song_id]
        target = ROOT / "lyrics" / group.lower().replace(" ", "-") / f"{song_id}.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"# {title}\n\n{body}\n", encoding="utf-8")
        records.append({
            "id": song_id,
            "title": title,
            "group": group,
            "artist": artist,
            "status": "public",
            "lyrics_file": target.relative_to(ROOT).as_posix(),
        })

    db = {"schema_version": 1, "catalog_version": "19.0", "songs": records}
    (ROOT / "database").mkdir(exist_ok=True)
    (ROOT / "database" / "songs.json").write_text(
        json.dumps(db, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"imported {len(records)} public songs; sealed songs excluded")


if __name__ == "__main__":
    main()

