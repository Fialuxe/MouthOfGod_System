# Miko

空に浮かんで、プレイヤーに指示を出す巫女です。Core にだけ依存します。Tutorial は、合図（`Cues`）を出すだけで、巫女を直接は触りません。

## 合図

名前は、すべて `miko.` から始めます。

| 合図 | 起きること |
|---|---|
| `miko.point` | 指さしをします。`MikoCueReceiver` の `Point Target` があれば、その方も向きます。 |
| `miko.follow` | プレイヤーのそば（右前）についてきます。 |
| `miko.stay` | いまの場所にとどまります。 |
| `miko.say.<id>` | `MikoLineBook` の `Lines` から `<id>` を引いて、字幕と音声を出します。先に Miko の `LineBook` を探し、無ければシーンにあるほかの `MikoLineBook` を探します。表情と指さしも、セリフに付けられます。 |
| `miko.hush` | しゃべるのをやめます。 |
| `miko.face.<name>` | 表情を変えます。`normal` `happy` `squint` `love` `sleep` `wink` `tired` です。 |

## 居場所のモード

`MikoMover` が、3 つのモードを切り替えます。

| モード | 動き |
|---|---|
| Stay | いまの場所にいます。 |
| Go | セリフの `Move To` に物を入れると、しゃべりはじめにその場所へ飛んで行き、着いたら Stay になります。コードからは `GoTo(Transform)` でも呼べます。 |
| Follow | プレイヤーのそばについてきます。近いときは動きません。 |

## セリフの足し方

セリフは、`MikoLineBook` の `Lines` に並べます。`MikoLineBook` は、次の 2 か所に置きます。

| 置き場所 | 入れるセリフ |
|---|---|
| Miko の子の `LineBook` | 巫女の共通のセリフです。見本の 3 つ（`welcome` `give` `thanks`）は、Prefab を最初に作るときに入ります |
| 場面のオブジェクト（例: チュートリアル 1 の Prefab `T1Fork`） | その場面だけのセリフです。担当者は、自分の場面の `MikoLineBook` だけを直します |

有効な `MikoLineBook` は、シーンのどこにあっても巫女が引けます。そのため、`Id` はシーン全体で重ならないようにします。重なると、Play を始めたときに警告が出ます。チュートリアルのセリフは、`t1-` のように場面の印を頭に付けます。

見本のセリフは、オブジェクトの名前が `LineBook` のときだけ入ります。場面のオブジェクトに `MikoLineBook` を足しても、見本は入りません。

1. `Lines` に行を足し、`Id` と `Text` を入れます。
2. 音声があれば `Voice` に入れます。無ければ字幕だけ出ます。
3. しゃべりながら指さすなら、`Point` を入れ、`Point Target` にシーンの物をドラッグします。シーンの物は、Prefab には入れられません。シーンに置いた Miko で入れます。
4. 移動するなら、`Move To` に行き先の物をドラッグします。`Speak After Move` を入れると、着いてからしゃべります。外すと、動きながらしゃべります。
5. 字幕の長さは、`Seconds` が 0 なら、音声の長さか文字数から決まります。文字数のときは、1 文字 0.06 秒に 1.5 秒を足し、最短 2 秒です（54 文字で約 4.7 秒）。値は `MikoSpeech` の Inspector で変えられます。巻物の大きさは、文字の量に合わせて変わります。

`Point Target` が空のセリフは、`MikoCueReceiver` の `Point Target`（既定の先）を使います。それも空なら、向きを変えません。

## Prefab の作り直し

メニューの「MouthOfGod/Miko/Generate Prefab」で作ります。Prefab は、Miko（空）の下に `Body`（モデルと動きの部品）と `LineBook`（セリフ）を置く形です。2 回目からは `Body` だけ作り直し、`LineBook` は触りません。セリフと、シーンの Miko に入れた指さす物は、残ります。目の位置は `MikoPrefabGenerator.cs` の定数に固定してあります。

## 字幕

字幕は、体験者の視線の下に開く巻物です。`MikoSpeech` がいつ出すかを決め、`SubtitleScroll` が見せます。行は `SubtitleLineBreaker` が、句読点を優先して分けます。

置き場所・文字の大きさ・動きは、`Assets/Data/SubtitleSettings.asset` で変えます。値の理由は [字幕の巻物](../../../docs/subtitle-design.md) にあります。

書体には、英語の文字と一部の漢字だけが入っています。日本語の字幕を出すときは、書体を作り直す必要があります。
