# Claude のルーティン（定期実行）の設定と引き継ぎ

自動化のうち、Claude が動くものは、claude.ai の **ルーティン**（https://claude.ai/code/routines）で動く。ルーティンは、**作ったアカウントに紐づく**（別のアカウントには引き継げない）。そのため、設定をここに書いておき、誰でも作り直せるようにする。

## 停止したルーティン

10 月の終了にともない、次の 2 つのルーティンは停止しました。claude.ai のルーティン画面（https://claude.ai/code/routines）で、無効にするか削除してください。対応するスキルは、リポジトリから削除済みです。

- 「MTG の議題」（毎週水曜）
- 「議事録（クラウド）」（API で呼ぶ）。GitHub の Secrets `MTG_ROUTINE_URL`・`MTG_ROUTINE_TOKEN`・`MTG_INBOX_FOLDER_ID`・`GDRIVE_SA_JSON` も、使わなくなりました

## いま動いているルーティン

| 名前 | いつ（日本時間） | 何をする | 指示文（そのまま貼る） |
|---|---|---|---|
| 週次の Issue 整理 | 毎週火曜 8:47 | 完了した Issue を閉じ、重複・担当なし・止まっているものを「Issue 整理（週次）」にまとめる。人に通じなかった Claude の質問を探し、`docs/question-lessons.md` に足す PR を作る | `issue-hygiene スキルに従って、Fialuxe/MouthOfGod_System の open の Issue を整理してください。確認は取らず、最後まで実行すること。` |
| 質問の言い直し（任意） | 30 分ごと（最短の間隔が 1 時間のときは 1 時間ごと） | コメントに `@claude` が付いたものと、Claude の質問・説明への「わからない」を探し、前提を補って言い直した返信を、同じ Issue・PR に書く（元の文は直さない）。対象が無ければ、何もせず終わる | `clarify-reply スキルに従って、直近 12 時間の @claude と「わからない」に返信してください。確認は取らず、最後まで実行すること。` |
| @claude の返信（すぐ） | 時刻なし（API で呼ぶ） | GitHub Actions の「Claude mention」が、owner・member・collaborator のコメントに `@claude` があったときだけ呼ぶ。渡されたコメント 1 件に、言い直しの返信、または「状況更新して」のような状況確認の答えを書く（どちらも読むだけで、Issue・PR は変えない） | `clarify-reply スキルに従って、渡された comment の URL のコメントに返信してください。確認は取らず、最後まで実行すること。` |
| 開発（dev-loop） | 1 日 2〜3 回（例: 10:13・15:13・21:13 JST）。最初は週 2 回から | PM が open の Issue から「Claude だけで実装できる小さな 1 件」を選び、engineer が実装し、reviewer が確かめて、PR にする（マージは人） | `dev-loop スキルに従って、open の Issue から 1 件を進めてください。確認は取らず、最後まで実行すること。` |
| コンフリクトの調査 | 時刻なし（API で呼ぶ） | GitHub Actions の「Conflict check」が、`main` が進んだとき・PR が更新されたときに open の PR を git で調べ、**新しくぶつかった PR があるときだけ**呼ぶ。merge-doctor が原因と解消の案を調べ、PR に 1 回だけコメントする（解消は人） | `merge-check スキルに従って、渡された prs の PR のコンフリクトを調べ、PR にコメントしてください。確認は取らず、最後まで実行すること。` |

- 「@claude の返信（すぐ）」は、リポジトリ `Fialuxe/MouthOfGod_System` を付け、スケジュールは付けず、**API トリガー**を足す。トークンを生成したら、GitHub の Secrets `MENTION_ROUTINE_URL`（`https://api.anthropic.com/v1/claude_code/routines/trig_…/fire`）と `MENTION_ROUTINE_TOKEN` に入れる。Secrets が無いあいだは、Actions が警告を出すだけ（ルーティンは呼ばない）。渡すのはコメントの URL だけで、呼ぶのは owner・member・collaborator のコメントに限る。owner（Fialuxe）以外は、30 分に 2 回まで（`.github/scripts/fire_mention.py`）。ワークフローは `main` に入ってから動く
- 「質問の言い直し」は任意。作らなくても、`@claude` を付ければ「@claude の返信（すぐ）」が返信する。作ると、`@claude` を付け忘れた「わからない」も拾える。使用量が気になるあいだは作らない。リポジトリ `Fialuxe/MouthOfGod_System` を付ける。`@claude` を付け忘れた「わからない」と、すぐの返信が失敗したときを拾う。返信は 1 回の実行で 3 件まで。同じコメントには、目印 `<!-- claude-clarify:<コメントの id> -->` で二度返信しない。
- 「開発（dev-loop）」は、リポジトリ `Fialuxe/MouthOfGod_System` を付ける。サブエージェントの定義は `.claude/agents/`（pm・engineer・reviewer）。**マージ・Issue のクローズはしない**（PR を作るまで）。1 回の実行で PR は 1 件まで。選ぶ条件は `.claude/agents/pm.md` にある（`docs/`・`tools/`・`.github/`・Unity の新規 `.cs`・`.asmdef` と、その `.meta` だけ。既存のシーン・プレハブ・`decision` などは除外）。
- 「コンフリクトの調査」は、リポジトリ `Fialuxe/MouthOfGod_System` を付け、スケジュールは付けず、**API トリガー**を足す。トークンを生成したら、GitHub の Secrets `CONFLICT_ROUTINE_URL`（`https://api.anthropic.com/v1/claude_code/routines/trig_…/fire`）と `CONFLICT_ROUTINE_TOKEN` に入れる。Secrets が無いあいだは、Actions が PR に警告を出すだけ（ルーティンは呼ばない）。1 回に渡す PR は 5 件まで。同じコンフリクト（同じベース・同じファイルの組）は、PR のコメントの目印 `<!-- merge-doctor:… -->` で二度報告しない
- 作ったアカウント: 代表者の個人の Claude アカウント（研究室のアカウントは、GitHub の連携ができなかったため、使っていない）

## スキルは、リポジトリにある

> 上の表の指示文が使うスキル（`issue-hygiene`、`dev-loop` など）は、2026-11-24 にリポジトリから消しました。もう一度使うときは、git の履歴から戻します。

スキルは、リポジトリの `.claude/skills/` に置きます。たとえば `issue-hygiene` や `dev-loop` です。ルーティンに**リポジトリを追加すると、スキルは自動で読み込まれます**。ルーティンに入れるのは、最初の表の「指示文」の列にある文だけです。

## 日本語チェックも、リポジトリにある

ルーティンが書く Issue・PR・コメントの日本語は、別のモデル（Haiku）が読んで確かめます。読みにくければ、Claude が書き直してから投稿します。直すのは言い方だけで、事実・決定・数字・名前・やることは消しません。

仕組みは `.claude/settings.json` と `.claude/hooks/ja-check/` にあります。リポジトリを足したルーティンでは、自動で動きます。詳しくは [ja-check の README](../.claude/hooks/ja-check/README.md) にあります。

日報（Daily Digest）は Gemini で書いているので、このチェックは効きません。

## 作り直す手順（5 分）

1. claude.ai にログインして、GitHub を連携する: [claude.ai/connect-github](https://claude.ai/connect-github)。**GitHub には、リポジトリの持ち主（Fialuxe）でログインしておく**。Claude の GitHub アプリを、`MouthOfGod_System` に入れる（非公開の `MouthOfGod_transcripts` も使うなら、これも）
2. https://claude.ai/code/routines で、新しいルーティンを作る
3. **リポジトリに `Fialuxe/MouthOfGod_System` を足す**（ここを忘れると、スキルが読み込まれず、失敗する）
4. 上の表の「指示文」を貼り、「いつ」を設定する
5. 一度、手で実行して、結果（「Issue 整理（週次）」）が出ることを確かめる
6. **古いアカウントのルーティンを、止めるか消す**（二重に動くと、同じ Issue 整理が二重に出る）

## 注意

- **ルーティンを、外部のツール（API など）から作ると、リポジトリが設定されない**ことがある。その場合は、画面で、リポジトリを足す
- ルーティンは、作った人の Claude の使用量を使う。dev-loop のように長い文章を読むルーティンは、使用量が多いので、使用量の上限を確認する

## 引き継ぐとき（代表者が研究室を離れるとき）

1. 次の人が、上の手順で、自分のアカウントにルーティンを作る
2. 動いたことを確かめてから、前の人のルーティンを消す
3. この文書の「作ったアカウント」を書き換える
