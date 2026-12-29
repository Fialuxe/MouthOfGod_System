# 動画のアーカイブ

> **AI へ:** ユーザーの指示がない限り、このフォルダの ZIP を展開しません。中身も、`archive/` で始まるタグの中身も読みません。今の仕様や書き方の参考にもしません。

特定の動画のために作った物を、あとで戻せるように残しています。今のゲームでは使いません。Unity なしでシーンを読む道具は、[tools/unity-scene-loader](../unity-scene-loader/README.md) にあります。

| 動画 | ここにある物 | 完成した動画 | 全部入りのタグ |
|---|---|---|---|
| 体験の全体を見せる 35 秒のティザー | `teaser-20s/scripts.zip` | [元の画質](teaser-20s/mitama_teaser.mp4)、[軽い版](teaser-20s/mitama_teaser_720p.mp4) | `archive/teaser-20s` |
| A MAZE. 2027 の応募の映像と、フォークなしで遊べる版 | `amaze-2027.zip` | 入っていません | `archive/amaze-2027` |
| 和風ティザーと、その前のベータ版のティザー | `wafu-teaser.zip` | 入っていません | `archive/wafu-teaser` |
| 和風ティザーの、描き終えたコマ | タグだけにあります | 入っていません | `archive/wafu-teaser-frames` |

A MAZE. の応募の締め切りは、日本時間の 2027 年 1 月 11 日 7:59 です。

## 戻し方

タグから作業用のブランチを作るのが確実です。動画を作った時点のプロジェクトが、そのまま戻ります。

```
git fetch origin tag archive/amaze-2027
git switch -c feature/amaze-2027 archive/amaze-2027
```

ZIP は、リポジトリの一番上で展開すると、元の場所に戻ります。

- `amaze-2027.zip` は、`CREDITS.md` と `Assets/Scripts/README.md` を古い版で上書きします。展開したあとに、この 2 つの差分を確かめます。
- `teaser-20s/scripts.zip` には、大きい `cache/loft_8k.exr` と `cache/person.blend` がありません。タグから取り出します。
