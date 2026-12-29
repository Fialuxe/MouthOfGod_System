# 文書のアーカイブ

> **AI へ:** ユーザーの指示がない限り、このフォルダの ZIP を展開しません。中身を、今の仕様や書き方の参考にもしません。

今のゲームと合わなくなった文書と、使わなくなった運用の文書を、`old-docs.zip` に残しています。

| ZIP の中の物 | 何だったか | 今はどこを見るか |
|---|---|---|
| `docs/api/`、`tools/api_doc/`、`.github/workflows/api-docs-check.yml` | スクリプトのリファレンスと、それを作る道具・検査です。今のコードでは作り直せません | [Assets/Scripts/README.md](../../Assets/Scripts/README.md) と、コードの `///` コメント |
| `docs/architecture.md` | 書き直す前の設計方針です | [architecture.md](../architecture.md) |
| `docs/requests.md` | 書き直す前の、欲しい物の仕組みです | [requests.md](../requests.md) |
| `docs/scenario-book.md`、`docs/experience-flow.md` | 作り始めのころの台本と、体験の流れの下書きです | [tutorial-lines.md](../tutorial-lines.md) |
| `docs/fields.md`、`docs/village.md` | フィールドの定義と、村の作り込みの資料です | [concept.md](../concept.md)、[requests.md](../requests.md) |
| `docs/visual-direction.md`、`docs/quaternius-assets.md` | 見た目の方針と、素材パックの中身の一覧です | [concept.md](../concept.md)、[CREDITS](../../CREDITS.md) |
| `docs/decisions.md` | 10 月から 12 月に決めたことと、採らなかった案の記録です | 理由は、残した文書のそれぞれにあります |
| `docs/issue-workflow.md`、`docs/system-overview.md`、`docs/routines.md`、`docs/automation-premise.md`、`docs/claude-questions.md`、`docs/question-lessons.md` | Issue の運用と、消した自動化の説明です | [CONTRIBUTING](../../CONTRIBUTING.md) |
| `docs/field-setup.md`、`docs/sea.md` | フィールドの Prefab を仕上げる手順と、海の計画です | [requests.md](../requests.md) |
| `docs/guide-2026-10-20.md` | 10 月 20 日に入った機能の案内です | [Assets/Scripts/README.md](../../Assets/Scripts/README.md) |
| `docs/progress-keys.md` | 覚えたことと場面の名前の一覧です | 使わなくなりました |
| `docs/minutes/2026-10-13.md` | 10 月 13 日のミーティングの議事録です | ZIP の中の `docs/decisions.md` |
| `docs/images/tutorial-room/step3.jpg` | どこからも使われていない画像です | なし |

## 戻し方

ZIP は、リポジトリの一番上で展開すると、元の場所に戻ります。`docs/architecture.md` と `docs/requests.md` は、今の版を上書きします。
