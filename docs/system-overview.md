# 仕組みの全体図（何が、どこで、動いているか）

![GitHub](https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white)
![Claude](https://img.shields.io/badge/Claude-D97757?style=flat-square&logo=anthropic&logoColor=white)

このプロジェクトの運用（Issue の整理、開発の補助）を支える自動化の全体図です。

> 直す人へ: [仕組みの前提](automation-premise.md)（補助線であって決まりではない。人の負荷を増やさない）

> 2026-10 で終了したため、ミーティングの議事録機能（録音・文字起こし・議題 Issue・議事録の PR）は停止し、削除しました。過去の議事録は `docs/minutes/` に記録として残しています。

> ロードマップと活動記録は 2026-12-29 に止めました。日次のふりかえり（Daily Digest）と、API 文書の検査も止まっています。もう一度使うときは、`gh workflow enable <ファイル名>` で動かせます。

## 1. GitHub Actions

| 名前 | 状態 | いつ動く | 何をする |
|---|---|---|---|
| **Coupling check** | 動いている | `Assets/Scripts/**` を触る PR | 機能どうしの直接参照を警告する |
| **Conflict check** | 動いている | `main` が進んだとき、PR が更新されたとき | open の PR のコンフリクトを調べる。新しくぶつかった PR があれば、Claude のルーティンを呼ぶ |
| **Claude mention** | 動いている | コメントに `@claude` が付いたとき | Claude のルーティンを呼ぶ |
| **Calendar sync** | 動いている | 毎日 6:17（日本時間） | チームのカレンダーの 3 週間分の予定を、非公開リポジトリに書く |
| **Roadmap & Activity**（`roadmap.yml`） | 止めた | なし | ロードマップと活動記録の Issue、README の図を作る |
| **Daily Digest**（`daily-digest.yml`） | 止めた | なし | 1 日の変化を Gemini でまとめて Slack に送る |
| **API docs check**（`api-docs-check.yml`） | 止めた | なし | API 文書の作り直し忘れを警告する |

設定は `.github/workflows/` にあります。

## 2. Claude のルーティン

claude.ai の上で動きます。設定は [routines.md](routines.md) にあります。

- 週次の Issue 整理は動いています。結果は [#223](https://github.com/Fialuxe/MouthOfGod_System/issues/223) に出ます。
- ルーティンが使うスキル（`issue-hygiene`、`dev-loop`、`merge-check`、`clarify-reply`、`suggest-leading`）は、2026-11-24 にリポジトリから消しました。そのため、ほかのルーティンがいまも正しく動くかは未確認です。

## 3. 詳しい手順

- 担当の役割、ラベル、「決めること」の Issue の決まり: [issue-workflow.md](issue-workflow.md)
- コード側（Unity）の設計: [docs/architecture.md](architecture.md)
