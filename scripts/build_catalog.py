#!/usr/bin/env python3
"""Validate public song records and render their recording links and index."""

import argparse
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "database" / "songs.json"
OUTPUT = ROOT / "exports" / "PUBLIC_SONGS.md"
START = "<!-- public-recordings:start -->"
END = "<!-- public-recordings:end -->"


def validate(songs):
    ids = set()
    pages = set()
    recording_urls = set()
    for song in songs:
        if song["status"] != "public" or song["id"] in ids:
            raise ValueError(f"invalid public status or duplicate song id: {song['id']}")
        ids.add(song["id"])
        page = (ROOT / song["lyrics_file"]).resolve()
        if not page.is_relative_to(ROOT / "lyrics") or page in pages or not page.is_file():
            raise ValueError(f"invalid, missing or duplicate song page: {song['lyrics_file']}")
        pages.add(page)
        for rec in song.get("recordings", []):
            url = rec["url"]
            clip_id = urlsplit(url).path.rsplit("/", 1)[-1]
            if rec["platform"] != "Suno" or url != f"https://suno.com/song/{UUID(clip_id)}":
                raise ValueError(f"invalid Suno recording URL: {url}")
            if url in recording_urls or not rec["title"].strip() or not rec["artist"].strip():
                raise ValueError(f"duplicate recording or missing credit: {url}")
            recording_urls.add(url)
            timestamp = datetime.fromisoformat(rec["created_at"].replace("Z", "+00:00"))
            if timestamp.utcoffset() is None:
                raise ValueError(f"created_at requires a timezone: {url}")
        publication_urls = set()
        for item in song.get("publications", []):
            page_url, embed = item["page_url"], item["audio_embed"]
            if item["platform"] != "note" or not page_url.startswith("https://note.com/"):
                raise ValueError(f"invalid note article: {page_url}")
            if not embed.startswith("https://note.com/embed/sounds/"):
                raise ValueError(f"invalid note audio player: {embed}")
            if (page_url, embed) in publication_urls:
                raise ValueError(f"duplicate note reference: {page_url}")
            publication_urls.add((page_url, embed))
            if not all(item[k].strip() for k in ("page_title", "publisher", "display_name", "scope")):
                raise ValueError(f"incomplete publication credit: {page_url}")
            if "duration_seconds" in item and (type(item["duration_seconds"]) is not int or item["duration_seconds"] <= 0):
                raise ValueError(f"invalid player duration: {embed}")
            if datetime.fromisoformat(item["published_at"]).utcoffset() is None:
                raise ValueError(f"published_at requires a timezone: {page_url}")
    if not ids or pages != {p.resolve() for p in (ROOT / "lyrics").rglob("*.md")}:
        raise ValueError("catalog does not match the song pages in lyrics/")


def recording_link(rec):
    version = f"（{rec['version']}）" if "version" in rec else ""
    return f"[{rec['title']}]({rec['url']}){version}"


def publication_line(item):
    published = datetime.fromisoformat(item["published_at"]).isoformat(sep=" ", timespec="minutes")
    title = item.get("playback_title", "音声プレーヤー")
    label = f"[{title}]({item['audio_embed']})"
    if "playback_title" in item:
        label = f"プレイヤー表示「{label}」"
    if "duration_seconds" in item:
        minutes, seconds = divmod(item["duration_seconds"], 60)
        label += f"（{minutes}:{seconds:02d}）"
    return (f"[{item['page_title']}]({item['page_url']})（{item['publisher']}、{published}）。"
            f"記事中の呼称「{item['display_name']}」。{item['scope']} "
            f"{label}。")


def readme_text(db, original):
    songs = db["songs"]
    counts = Counter(song["group"] for song in songs)
    linked = [song for song in songs if song.get("recordings")]
    recordings = sum(len(song["recordings"]) for song in linked)
    articles = {item["page_url"] for song in songs for item in song.get("publications", [])}
    lines = [f"## 公開曲台帳 v{db['catalog_version']}", "",
             f"台帳には{len(songs)}作品を収録。[本人Sunoプロフィール]({db['source_profiles']['suno']})で"
             f"確認した公開音源は{len(linked)}作品・{recordings}録音。この台帳で音声を確認した作者のnote記事は"
             f"{len(articles)}本。記事の掲載日時とSunoの作成日時を別々に記録する。[作品別一覧](exports/PUBLIC_SONGS.md)",
             "", "| 公開台帳の分類 | 作品数 |", "| --- | ---: |"]
    lines.extend(f"| {group} | {count} |" for group, count in counts.items())
    lines.append(f"| **合計** | **{len(songs)}** |")
    start, end = "<!-- catalog-summary:start -->", "<!-- catalog-summary:end -->"
    if original.count(start) != 1 or original.count(end) != 1:
        raise ValueError("missing catalog summary markers in README")
    before, after = original.split(start)
    _, after = after.split(end)
    return before + start + "\n\n" + "\n".join(lines) + "\n\n" + end + after


def distribution_line(release):
    announcement = (
        f"{release['as_of']}の作者告知では、{release['artist']}／{release['label']}、"
        f"{release['distributor']}経由で{release['status']}。"
        f"当時の予定は{release['scheduled_local_date']} {release['local_time']}（{release['timezone_policy']}）。"
        f"[作者の告知]({release['announcement_url']}) ／ [HyperFollow]({release['presave_url']})"
    )
    listings = []
    for item in release.get("store_listings", []):
        minutes, seconds = divmod(item["duration_seconds"], 60)
        listings.append(
            f"[{item['platform']}（{item['market']}）]({item['url']}) の掲載を{item['observed_on']}に確認。"
            f"配信日 {item['release_date']}、名義 {item['artist']}、{minutes}:{seconds:02d}、{item['rights']}。"
        )
    return " ".join([*listings, announcement])


def song_page(song, original):
    records = song.get("recordings", [])
    release = song.get("distribution")
    if original.count(START) != original.count(END) or original.count(START) > 1:
        raise ValueError(f"invalid recording section in {song['lyrics_file']}")
    lines = []
    if records:
        lines.extend(["## 公開音源", "",
                      "| Suno掲載名・版 | 公開名義 | Suno作成日時（UTC） |",
                      "| --- | --- | --- |"])
        for rec in records:
            lines.append(f"| {recording_link(rec)} | {rec['artist']} | {rec['created_at']} |")
    if song.get("publications"):
        if lines:
            lines.append("")
        lines += ["## note掲載", ""]
        lines.extend("- " + publication_line(item) for item in song["publications"])
    if release:
        lines.extend(["", "## ストア配信", "", distribution_line(release)])
    if START in original:
        left, tail = original.split(START)
        _, right = tail.split(END)
    else:
        if not lines:
            return original
        left, right = original + ("\n" if original.endswith("\n") else "\n\n"), "\n"
    section = START + "\n\n" + "\n".join(lines) + "\n\n" + END if lines else ""
    return left + section + right


def render(songs, profile):
    count = sum(len(s.get("recordings", [])) for s in songs)
    note_pages = {item["page_url"] for song in songs for item in song.get("publications", [])}
    lines = [
        "# LLM48 Project — Public Songs", "",
        "<!-- Generated by scripts/build_catalog.py. Do not edit directly. -->", "",
        f"公開曲台帳 **{len(songs)}作品**。このうち本人の[Suno公開プロフィール]({profile})で"
        f"個別ページを確認した音源は **{count}件**。音声埋込を確認した作者のnote記事は **{len(note_pages)}本**。",
        "", "Suno作成日時は音源データの created_at（UTC）。公開日・配信日とは別に記録する。", "",
    ]
    groups = dict.fromkeys(song["group"] for song in songs)
    for group in groups:
        lines += [f"## {group}", ""]
        for song in (s for s in songs if s["group"] == group):
            lines.append(f"- [{song['title']}](../{song['lyrics_file']}) — {song['artist']}")
            for rec in song.get("recordings", []):
                lines.append(f"  - Suno {recording_link(rec)} ／ {rec['artist']} ／ {rec['created_at']}")
            for item in song.get("publications", []):
                lines.append("  - note " + publication_line(item))
            if "distribution" in song:
                lines.append("  - " + distribution_line(song["distribution"]))
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Check generated documents without writing")
    args = parser.parse_args()
    db = json.loads(DB.read_text(encoding="utf-8"))
    songs = db["songs"]
    validate(songs)

    readme = ROOT / "README.md"
    expected = {
        OUTPUT: render(songs, db["source_profiles"]["suno"]),
        readme: readme_text(db, readme.read_text(encoding="utf-8")),
    }
    for song in songs:
        path = ROOT / song["lyrics_file"]
        text = path.read_bytes().decode("utf-8")
        expected[path] = song_page(song, text)
    changed = [p for p, text in expected.items() if not p.exists() or p.read_bytes() != text.encode("utf-8")]
    if args.check and changed:
        raise SystemExit("stale output: " + ", ".join(str(p.relative_to(ROOT)) for p in changed))
    for p in changed:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(expected[p].encode("utf-8"))
    recordings = sum(len(s.get("recordings", [])) for s in songs)
    publications = sum(len(s.get("publications", [])) for s in songs)
    print(f"validated {len(songs)} public works, {recordings} Suno recordings, {publications} publication references")


if __name__ == "__main__":
    main()
