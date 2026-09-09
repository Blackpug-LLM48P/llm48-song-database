# LLM48 Song Database

LLM48 Projectの公開楽曲、歌詞、アルバム情報、Suno向けプロンプト、SDS（縁起的安全データシート）を管理する公式データベースです。

> 問題は起きていない。まだ観測されていないだけ。

## Contents

- `database/songs.json` — 公開楽曲の正規メタデータ
- `lyrics/` — 1曲1ファイルの歌詞・制作情報
- `exports/PUBLIC_SONGS.md` — 自動生成された公開曲一覧
- `scripts/build_catalog.py` — 一覧生成と整合性検査
- `assets/jackets/` — ジャケット画像配置用

## Current catalog

| Group | Songs |
|---|---:|
| LLM48 | 11 |
| Git Herb | 8 |
| RED TEAMING | 3 |
| Makishima Shoko | 1 |
| **Total** | **23** |

## Update workflow

1. `lyrics/`へ新曲のMarkdownを追加
2. `database/songs.json`へメタデータを追加
3. `python3 scripts/build_catalog.py --check`を実行
4. 生成差分を確認してcommit

公開リポジトリには公開済み楽曲のみ収録します。封印曲、未公開設定、内部制作メモは管理対象外です。

## Rights

Lyrics, characters, artwork and project lore are not released under an open-source license. All rights reserved unless otherwise stated. No software license is currently granted for repository content.

