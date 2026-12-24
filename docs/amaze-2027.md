# A MAZE. 2027 への応募

A MAZE. は、ベルリンで開かれる、変わったゲームと遊べるメディアの祭典です。この文書では、応募用に作った映像と、フォークがなくても遊べる版を説明します。

## 伝えたいこと

口は、食べるために奪う器官です。このゲームでは、口が与える側に回ります。

映像は、神の口の中から外を眺める形で進みます。見る人は、体験者と同じ側に立ちます。

## 映像の構成

順番は、初めて見る人の疑問の順に合わせました。1 拍は 0.5 秒です。

| 場面 | 長さ | 答える疑問 |
|---|---|---|
| `hook` | 20 拍 | これは何か。口から牛が出ます |
| `title` | 10 拍 | 題名は何か。口で遊ぶゲームだと言い切ります |
| `realback` | 16 拍 | 実写の後ろに敷く背景です。実写を渡したときだけ使います |
| `play` | 47 拍 | どう遊ぶか。1 人の願いを、刺す・含む・感じる・押すの順に通して見せます |
| `places` | 17 拍 | 場所で何が変わるか。同じ「弾む」が、海ではエビ、山ではキノコ、草原では豚、村ではニンジンになります |
| `wrong` | 約 32 拍 | 間違えるとどうなるか。小さな間違いを 2 つ見せてから、火を出して絵馬を割ります |
| `myth` | 22 拍 | なぜ口なのか。日本書紀の保食神（うけもちのかみ）の話を短く入れます |
| `gift` | 22 拍 | 何を感じてほしいか。奪ってきた口が、与えます |
| `end` | 24 拍 | 何を使って遊ぶか。最後に牛を吐き、神話の月に当てます |

村、村人、願いの絵馬、花、火、割れる絵馬は、どれもゲームの部品がその場で動いたものです。フォークは、仕組みを見せるための絵です。本物の装置の写真ではありません。

## 撮り直し方

`Assets/Scenes/Amaze.unity` を、次のように起動すると、場面ごとの動画と合図の時刻（`.csv`）が書き出されます。

```bash
Unity -batchmode -projectPath . \
  -executeMethod MouthOfGod.Flow.EditorTools.AmazeFilmExport.RecordFilm \
  -amazeFilm 書き出し先のフォルダ -amazeShots hook,title -amazeKeepEvery 1
```

- `-amazeShots` を省くと、全部の場面を撮ります。
- `-amazeKeepEvery 15` にすると、15 コマに 1 枚だけ残します。構図を確かめるときに使います。
- ffmpeg が必要です。

全部の場面を撮ったら、次のスクリプトで音を付けて 1 本にします。

```bash
tools/amaze-sound/assemble_film.sh 場面の動画のフォルダ 出力.mp4 [実写の動画] [green]
```

実写の動画を渡すと、題名のすぐ後に入ります。長さは 8 秒までです。

- 背景が透明な動画（ProRes 4444 の .mov など）を渡すと、人だけを水玉の背景に重ねます。
- 緑の布の前で撮った動画には、最後に `green` を付けます。緑を消して重ねます。
- それ以外の動画は、画面いっぱいに映します。

本物のフォークで遊ぶ人を 3〜5 秒撮って入れると、実在する作品だと伝わります。

台本は `Assets/Scripts/Flow/Amaze/AmazeFilm.cs` にあります。音の作り方は [tools/amaze-sound/README.md](../tools/amaze-sound/README.md) にあります。

## フォークなしで遊べる版

同じシーンを普通に Play すると、2 分の遊びが始まります。フォークも Quest も使いません。

| 操作 | キーボード | ゲームパッド |
|---|---|---|
| 噛む。押している間、食感が変わります | スペース | 下のボタン |
| 吐く | スペースを離す | ボタンを離す |
| 台のまわりを歩く | 左右の矢印 | 十字キーの左右 |

## 応募の条件

2026 年 12 月に、[公式ページ](https://2027.award.amaze-berlin.de/)と[応募条件](https://2027.award.amaze-berlin.de/sites/default/files/2026-11/conditions-of-participation-2027.pdf)で確かめました。

- 締め切りは、2027 年 1 月 10 日 23:59（中央ヨーロッパ時間）です。日本では 1 月 11 日 7:59 です。
- 応募料は、通常 50 ユーロです。
- 特別な装置を使う作品は、文章・写真・映像で応募できます。
- 生成 AI を大きく使った作品は、応募料の免除を受けられません。この映像とコードは、Claude が作りました。
- 作品の権利を、応募する人が持っている必要があります。

## 応募文の下書き

> **MOUTH OF GOD** is a game you play with your actual mouth.
>
> Villagers pray for food. You stab a cloud with a fork and put it in your mouth. A motor fills and empties the fork's tip, so the texture on your tongue keeps changing: firm, springy, limp. When it feels like the thing they prayed for, press the button and spit. Shrimp is born.
>
> Get it wrong and a pig lands on a farmer, and the prayer snaps in half.
>
> In the Nihon Shoki, a Japanese chronicle from 720 AD, the goddess Ukemochi serves dinner out of her own mouth. Her guest, the moon, is so disgusted that he kills her. We are hiring her replacement.
>
> All your life, your mouth has taken. Here, it gives.
