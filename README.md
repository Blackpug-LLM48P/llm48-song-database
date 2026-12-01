# LLM48 Song Database

LLM48 Projectの公開楽曲、歌詞、アルバム情報、Suno向けプロンプト、SDS（縁起的安全データシート）を管理する公式データベースです。

> 問題は起きていない。まだ観測されていないだけ。

## Contents

- `database/songs.json` — 公開楽曲の正規メタデータ
- `lyrics/` — 1曲1ファイルの歌詞・制作情報
- `exports/PUBLIC_SONGS.md` — 自動生成された公開曲一覧
- `scripts/build_catalog.py` — 一覧生成と整合性検査
- `assets/jackets/` — ジャケット画像配置用

<!-- catalog-summary:start -->

## 公開曲台帳 v19.3

台帳には30作品を収録。[本人Sunoプロフィール](https://suno.com/@llm48projects)で確認した公開音源は15作品・17録音。この台帳で音声を確認した作者のnote記事は2本。記事の掲載日時とSunoの作成日時を別々に記録する。[作品別一覧](exports/PUBLIC_SONGS.md)

| 公開台帳の分類 | 作品数 |
| --- | ---: |
| LLM48 | 11 |
| Git Herb | 8 |
| RED TEAMING | 3 |
| Makishima Shoko | 1 |
| 黒パグP名義 | 5 |
| 作者note掲載 | 2 |
| **合計** | **30** |

<!-- catalog-summary:end -->

v19.1でSunoの「黒パグP名義」に加えた5作品は「One Push Away」「Still Waiting for an Answer」「風」「ネット収入」「お世辞海峡」。この分類にはSuno上の公開名義を使う。作品内歌手の描写がある曲では、曲別ページにその根拠を記す。「Already Handled ♡」は「Human On The Loop」の英語録音。「Midnight Deploy」には日本語・英語の本人公開録音がある。

## 登録と生成

1. 作品の追加時は、公開できる曲別Markdownを `lyrics/` に作る。公開音源の参照だけを登録する場合は、曲紹介と出典で開始できる。
2. `database/songs.json` に作品の識別子、曲名、分類、名義、公開状態、曲別ファイルのパスを記録する。既存作品の別録音はその作品の `recordings` に追記する。
3. 個別録音にはSuno掲載名・本人の公開名義・曲URL・タイムゾーン付きの `created_at` を入れる。Suno作成日時、配信サービスへの提出、ストアでの提供開始は別の記録。ストア配信の決定が確認できた曲は `distribution` に発表時点・状態・根拠を記録する。
4. noteに掲載された音声は `publications` に、記事表題・記事中の呼称・掲載者・掲載日時・プレーヤーの表示名と尺・記事とプレーヤーのURLを記録する。掲載者名は歌唱者の役名と分ける。
5. `python3 scripts/build_catalog.py` で曲別ページの公開音源欄と一覧を生成する。`python3 scripts/build_catalog.py --check` で重複・参照先・生成結果を確認し、差分をレビューする。

旧 `scripts/import_legacy.py` はv19初期取り込み用。通常の追加と更新には上記の手順を使う。公開台帳の収録範囲は公開済みの資料と作者が公開した音源。封印曲、内部制作原稿、第三者のリミックスは取り込まない。

## Rights

Lyrics, characters, artwork and project lore are not released under an open-source license. All rights reserved unless otherwise stated. No software license is currently granted for repository content.

