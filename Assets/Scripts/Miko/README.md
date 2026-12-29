# Miko

空に浮かんで、体験者を案内する巫女です。参照するのは Core だけです。いつ何を話すかは、`Flow` の場面のスクリプトが決めます。

## 場面から呼ぶ

`Flow` の `Miko` を使います。

| 呼び方 | 起きること |
|---|---|
| `await Miko.Say(文, 声, 表情, 指さす先, 移動先)` | 話し終わるまで待ちます。文のほかは省けます |
| `Miko.SayNow(...)` | 待たずに話します |
| `Miko.Hush()` | 話すのをやめます |
| `await Miko.GoTo(場所)` | その場所へ飛んで行きます |
| `Miko.Follow()` / `Miko.Stay()` | 体験者のそばについて行きます / その場にとどまります |
| `Miko.PointAt(物)` | その物を指さします |
| `Miko.SetFace(表情)` | 表情を変えます |

移動先を渡すと、着いてから話し始めます。

## 部品

`MikoController` が、次の部品をまとめて動かします。

| 部品 | 役割 |
|---|---|
| `MikoSpeech` | 声を鳴らし、字幕を出します |
| `MikoMover` | 居場所を決めます。Stay・Follow・Go の 3 つがあります |
| `MikoFace` | 目の形とまばたきです |
| `MikoGesture`、`MikoPointer` | 指さしです |
| `MikoFloat` | ゆっくり上下に揺れ、体験者の方を向きます |

## セリフ

- 文は、場面のスクリプトに英語で書きます。声は、場面のオブジェクトの Inspector に入れます。空なら、字幕だけが出ます。
- 話している間に次のセリフが来たら、いちばん新しい 1 つだけを待たせます。
- 声がないときの字幕の長さは、文字数で決まります。1 文字 0.06 秒に 1.5 秒を足し、最短 2 秒です。値は `MikoSpeech` の Inspector で変えます。
- セリフの一覧と、そう決めた理由は [docs/tutorial-lines.md](../../../docs/tutorial-lines.md) にあります。

## 字幕

字幕は、体験者の視線の下に開く巻物です。`MikoSpeech` がいつ出すかを決め、`SubtitleScroll` が見せます。行は `SubtitleLineBreaker` が、句読点を優先して分けます。

置き場所・文字の大きさ・動きは、`Assets/Data/SubtitleSettings.asset` で変えます。値の理由は [字幕の巻物](../../../docs/subtitle-design.md) にあります。

書体には、英語の文字と一部の漢字だけが入っています。日本語の字幕を出すときは、書体を作り直す必要があります。
