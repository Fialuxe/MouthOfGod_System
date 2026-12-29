# Claude のルーティン（定期実行）

ルーティンは、claude.ai の上で決まった時刻に動く Claude です（https://claude.ai/code/routines）。作ったアカウントに紐づき、別のアカウントには引き継げません。いまは、代表者の個人のアカウントにあります。

## 動いているルーティン

| 名前 | いつ（日本時間） | 何をする | 指示文（そのまま貼る） |
|---|---|---|---|
| 週次の Issue 整理 | 毎週火曜 8:47 | 完了した Issue を閉じ、重複・担当なし・止まっているものを「Issue 整理（週次）」にまとめる。人に通じなかった Claude の質問を探し、`docs/question-lessons.md` に足す PR を作る | `issue-hygiene スキルに従って、Fialuxe/MouthOfGod_System の open の Issue を整理してください。確認は取らず、最後まで実行すること。` |

結果は [#223](https://github.com/Fialuxe/MouthOfGod_System/issues/223) に出ます。指示文にあるスキル `issue-hygiene` は、2026-11-21 にリポジトリから消しました。そのあとも、週次の更新は続いています。

ルーティンが書く日本語は、投稿の前に別のモデルが読んで確かめます（[ja-check の README](../.claude/hooks/ja-check/README.md)）。

## 使わなくなったルーティン

次のルーティンは使いません。claude.ai の画面に残っていたら、止めるか消します。

- MTG の議題、議事録（クラウド）
- 質問の言い直し、@claude の返信（すぐ）
- 開発（dev-loop）
- コンフリクトの調査

## 作り直すとき

1. claude.ai にログインし、[GitHub を連携します](https://claude.ai/connect-github)。GitHub には、リポジトリの持ち主（Fialuxe）でログインしておきます。
2. ルーティンの画面で新しく作り、リポジトリに `Fialuxe/MouthOfGod_System` を足します。
3. 上の表の指示文を貼り、時刻を設定します。
4. 一度手で実行し、#223 が更新されることを確かめます。
5. 前のアカウントのルーティンを消します。残すと、同じ整理が二重に動きます。

ルーティンは、作った人の Claude の使用量を使います。
