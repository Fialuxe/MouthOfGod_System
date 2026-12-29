# Mouth of God

![空に浮かぶ小さな世界。雲が周りを囲み、奥に巫女と点数の板が見える](docs/images/readme/world.jpg)

**口の中の食感だけを頼りに、食べ物を生み出す VR ゲームです。**

あなたは、村で信仰されている神様です。雲を口に含むと、食感が次々に変わります。「これだ」と感じた瞬間にボタンを押すと、その食べ物が口から生まれます。飢えた村人に届けて、小さな世界に恵みを取り戻してください。

> *Mouth of God is a VR game you play with your mouth. Pierce a cloud with a haptic fork, put it in your mouth, and feel its texture change. Press the button at the right moment, and food is born from your mouth to save a starving village.*

[ティザー動画を見る（35 秒）](https://github.com/Fialuxe/MouthOfGod_System/blob/develop/tools/archive/teaser-20s/mitama_teaser_720p.mp4)。動画は CG で作ったイメージ映像で、実際のゲーム画面ではありません。このページの画像は、開発中のゲームの画面です。

## 遊び方

| 1. 雲を口に含む | 2. 食感を選んで、生み出す |
|---|---|
| ![フォークの先に小さな雲が付き、「Now bring it to your mouth.」と字幕が出ている](docs/images/readme/1-taste.jpg) | ![りんごが、雲に乗って目の前に現れている](docs/images/readme/2-create.jpg) |
| フォークで雲を刺し、先を口に入れます。口の中で、食感が次々に変わります。 | 欲しい食感になったらボタンを押し、フォークを口から抜きます。食べ物が口から飛び出します。 |

| 3. 村人に届ける | 4. 間違えると…… |
|---|---|
| ![かぼちゃが届いた村に花びらが舞い、村人が立っている](docs/images/readme/3-deliver.jpg) | ![海のそばで、間違って届いた食べ物が燃えている](docs/images/readme/4-wrong.jpg) |
| 村人は、欲しい物を絵馬に描いて掲げます。願いが叶うと花が咲き、村に恵みが戻ります。 | 頼まれていない物は燃え、近くの村人が倒れてしまいます。 |

生まれる食べ物は、食感と、**あなたが立っている場所**で決まります。同じ食感でも、村の前ではにんじんに、海の前では魚になります。山・海・草原・村の周りを歩いて、届ける場所を選びます。

## 物語

神様は、村の人々が供える食べ物を食べて暮らし、その食感を覚えていました。

ある年、村を飢饉が襲います。山の木に実がならず、海から魚が消えました。

神様は雲を食べ、覚えている食感を頼りに、食べ物を口から生み出します。小さな巫女が、その力の使い方を教えてくれます。

## 体験の流れ

1. **導入**: 絵巻の動画で、神様と村の話を見ます。
2. **稽古の間**: 巫女に教わりながら、4 つの段で練習します。
3. **本編（2 分）**: 小さな世界の周りを歩き、村人の願いに応えます。続けて届けると、点の倍率が上がります。
4. **終わり**: 点数が出て、「THE END」の掛け軸が下ります。

語りと画面の文は、すべて英語です。

## しくみ

- **触感フォーク**: Arduino がモーターを動かし、先端の中身の量を変えます。これで食感が変わります。いまは 6 段階です。
- **VR**: Meta Quest を PC につないで動かします。
- **ゲーム**: Unity 6 で作っています。

---

## 開発する人へ

最新の版は `develop` ブランチにあります。Unity 6000.0.73f1 で開き、`Assets/Scenes/Tutorial.unity` から Play すると、最初から通して遊べます。フォークがなくても、[キーボードやコントローラーで試せます](docs/device-mock.md)。

| 知りたいこと | 文書 |
|---|---|
| 準備のしかたと、開発の決まり | [CONTRIBUTING.md](CONTRIBUTING.md) |
| 設計の考え方 | [docs/architecture.md](docs/architecture.md) |
| スクリプトの使い方 | [Assets/Scripts/README.md](Assets/Scripts/README.md) |
| 決めたことと、その理由 | [docs/decisions.md](docs/decisions.md) |
| 体験の流れとセリフ | [docs/tutorial-lines.md](docs/tutorial-lines.md)、[docs/experience-flow.md](docs/experience-flow.md) |
| 見た目の方針 | [docs/visual-direction.md](docs/visual-direction.md) |
| そのほかの文書 | [docs/README.md](docs/README.md) |
| 使っている素材とライセンス | [CREDITS.md](CREDITS.md) |

### プロジェクト管理

やることは [Issue](https://github.com/Fialuxe/MouthOfGod_System/issues) に書きます。ラベルと担当の扱いは [docs/issue-workflow.md](docs/issue-workflow.md) にあります。
