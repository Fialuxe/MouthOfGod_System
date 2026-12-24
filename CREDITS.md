# CREDITS

この repo に入っている外部素材の一覧です。素材を入れる PR で 1 行足します（ルールは [CONTRIBUTING 第 7 章](CONTRIBUTING.md#5-外部素材)）。
各パックの中身（どんなパーツがあるか）は [docs/](docs/) を参照してください。

## Quaternius

作者: [Quaternius](https://quaternius.com/)（[Patreon](https://www.patreon.com/quaternius)）。すべて **CC0 1.0**（パブリックドメイン。クレジットは必須ではないが、敬意を表して載せている）。

| パック | ライセンス | 置き場所 |
|---|---|---|
| Animated Fish Pack | CC0 1.0 | `Assets/ArtisticResources/ThirdParty/Quaternius/Animated Fish Pack by @Quaternius/` |
| Farm Animals | CC0 1.0 | `Assets/ArtisticResources/ThirdParty/Quaternius/Farm Animals by @Quaternius/` |
| Farm Buildings (Sept 2018) | CC0 1.0 | `Assets/ArtisticResources/ThirdParty/Quaternius/Farm Buildings - Sept 2018/` |
| Medieval Village MegaKit (Standard) | CC0 1.0 | `Assets/ArtisticResources/ThirdParty/Quaternius/Medieval Village MegaKit[Standard]/` |
| Shoji Interior（[Poly Pizza](https://poly.pizza/m/JHWjGn5rtL)、glb から FBX に変換） | CC0 1.0 | `Assets/ArtisticResources/ThirdParty/Quaternius/Shoji Walls - Poly Pizza/` |
| Ultimate Animated Animals (July 2021) | CC0 1.0 | `Assets/ArtisticResources/ThirdParty/Quaternius/Ultimate Animated Animals - July 2021/` |
| Ultimate Animated Character Pack (Nov 2019) | CC0 1.0 | `Assets/ArtisticResources/ThirdParty/Quaternius/Ultimate Animated Character Pack - Nov 2019/` |
| Ultimate Food Pack (Oct 2019) | CC0 1.0 | `Assets/ArtisticResources/ThirdParty/Quaternius/Ultimate Food Pack - Oct 2019/` |

ライセンスの原文は、各パックのフォルダの `License.txt`（MegaKit は `License_Standard.txt`）。

## Kenney

作者: [Kenney](https://kenney.nl/)。**CC0 1.0**（パブリックドメイン。クレジットは必須ではないが、敬意を表して載せている）。

| パック | ライセンス | 置き場所 |
|---|---|---|
| Music Jingles（`jingles_PIZZI00`〜`05`。物が届いたときの音） | CC0 1.0 | `Assets/ArtisticResources/ThirdParty/Kenney/Audio/`。標準の成功の音として、`jingles_PIZZI02` を `Assets/Resources/Sounds/Village/Done.ogg` に複製している |

ライセンスの原文は、フォルダの `License.txt`。失敗の音（`Assets/Resources/Sounds/Village/Missed.wav`）は外部素材ではなく、このリポジトリで作った音です。

## MatrixRex

作者: [MatrixRex](https://github.com/MatrixRex)。**MIT License**（再配布可。著作権表示とライセンス文を残す）。

| パック | ライセンス | 置き場所 |
|---|---|---|
| [Uber Stylized Water](https://github.com/MatrixRex/Uber-Stylized-Water) v1.1.6（川・海の水のシェーダー。URP） | MIT | `Assets/ArtisticResources/ThirdParty/MatrixRex/Uber Stylized Water/` |

ライセンスの原文は、フォルダの `LICENSE.txt`。同梱の `Third Party/` の 2 つ（ShaderGraphVariables・URP_ShaderGraphCustomLighting、作者 Cyanilux）も MIT で、原文はそれぞれのフォルダの `LICENSE`。

## FONTDASU

作者: [FONTDASU](https://fontdasu.com/)（The Shippori Mincho Project Authors）。**SIL Open Font License 1.1**（同梱と再配布ができる。著作権表示とライセンス文を残す）。

| 書体 | ライセンス | 置き場所 |
|---|---|---|
| [Shippori Mincho B1](https://github.com/google/fonts/tree/main/ofl/shipporiminchob1) Bold（チュートリアルの部屋と字幕で使う文字だけを抜き出したもの） | SIL OFL 1.1 | `Assets/ArtisticResources/ThirdParty/FONTDASU/Shippori Mincho B1/` |

ライセンスの原文は、フォルダの `OFL.txt`。

## ambientCG

作者: [ambientCG](https://ambientcg.com/)（Lennart Demes）。**CC0 1.0**（表示なしで使え、直して再配布できる）。[ライセンスの説明](https://docs.ambientcg.com/license/)。

| 素材 | 使い方 | 置き場所 |
|---|---|---|
| [Paper 001](https://ambientcg.com/view?id=Paper001) | 字幕の巻物の紙のざらつき。繊維を描き足し、`SubtitlePaper.png` にした。元の絵は入れていない | `Assets/Prefabs/Miko/Subtitle/` |
| [Wood 048](https://ambientcg.com/view?id=Wood048) | 村人が掲げる絵馬の木目。明るさだけを取り出し、`PlaqueWood.png` にした。元の絵は入れていない | `Assets/Prefabs/Village/WishPlaque/` |

## このリポジトリで作った素材

外部の素材・画像・モデルは使っていません。Claude Code が Blender と Python のスクリプトで作りました。ライセンスの条件はありません。

| 素材 | 使う所 | 置き場所 |
|---|---|---|
| 雲 3 種（`Cloud.fbx`、`Cloud_Gradient.png`） | 刺す雲 | `Assets/ArtisticResources/Original/` |
| 食べ物を乗せる飛雲（`FoodCloud.fbx`、`FoodCloud_Gradient.png`） | 食べ物が口から出る演出 | 同上 |
| 竹垣 3 種と門（`VillageFence.fbx`、`VillageFence_Palette.png`） | 村の囲い | 同上 |
| 大地・岩の尾根・村の地面・松・鳥居と祠・石灯籠・しめ縄（`Land.fbx`、`Land_Palette.png`） | 4 つのフィールドを載せる大地 | 同上 |
| 稽古の間の台・縄と紙垂・三方・掛け軸・額・柱（`TutorialRoom.fbx`。色は `Land_Palette.png`） | チュートリアルの部屋 | 同上 |
| 掛け軸の絵（`Step1.png`〜`Step4.png`）、砂紋・霞・空のシェーダー | チュートリアルの部屋 | `Assets/Prefabs/Tutorial/Room/` |
| 字幕の巻物の軸（`SubtitleScroll.fbx`）と、紙・軸のシェーダー（[説明](docs/subtitle-design.md)） | 巫女の字幕 | `Assets/ArtisticResources/Original/`、`Assets/Prefabs/Miko/Subtitle/` |
| 炎 3 種（`WrongFoodFlame.fbx`、`WrongFoodFlame_Gradient.png`） | 失敗の火 | 同上 |
| 割れた絵馬（`WishPlaqueBroken.fbx`） | 願いが叶わなかった村人の絵馬 | 同上。`WishPlaque.fbx` を `tools/wish-plaque/make_broken_plaque.py` で切った物 |
| 燃える音・絵馬が割れる音・倒れる音（`WrongFoodBurn.wav`・`WishPlaqueBreak.wav`・`VillagerCollapse.wav`） | 失敗の演出 | `Assets/Audio/Effects/`。計算だけで合成した音で、作るスクリプトは `tools/wrong-food-sounds/` |
| 墨と焦げ跡の絵（`InkSplash.png`・`InkRing.png`・`InkWisp.png`・`InkDrop.png`・`Scorch.png`） | 失敗のパーティクルと火 | 同上 |
| 花びらと花（`Blossom.fbx`、`Blossom_Palette.png`）、光の輪の絵（`BlossomRing.png`） | 欲しい物が届いたときの演出 | `Assets/ArtisticResources/Original/`。作るスクリプトは `tools/blossom/` |
| 村人の動き（`Villager_Hungry`・`Collapse`・`Collapsed`・`GetUp`・`Startle`・`Slump`） | 村人 | `Assets/Prefabs/Village/` |
| 和装の村人 4 人（`Villager_Farmer`・`FarmWoman`・`Maiden`・`Elder` の `.fbx`、`Villager_Palette.png`） | 村の村人 | `Assets/ArtisticResources/Original/`。作るスクリプトは `tools/villager-models/` |
| 和装の海・草原・山の人 14 人（`Villager_Sea_*`・`Villager_Grass_*`・`Villager_Mount_*` の `.fbx`、`Villager_Palette_Fields.png`） | 海・草原・山の人 | `Assets/ArtisticResources/Original/`。作るスクリプトは `tools/villager-models/fields.py` |

村人の動きは、Quaternius の Ultimate Animated Character Pack（CC0 1.0）の骨組みと基本の姿勢を元にしています。`Villager_Slump` は、同じパックの Defeat の途中の姿勢を使っています。

和装の人物は、どれも同じパックの体（`Kimono_Male`・`BaseCharacter`）と骨組み（`Casual_Male`）を土台にし、服・髪・小物を作り足しました。土台は CC0 1.0 なので、商用で使うことも、直して配ることもできます。
ライセンスは、このリポジトリのほかの自作物と同じ扱いです。リポジトリ全体のライセンスは、まだ決まっていません。

## 導入の動画

`Assets/StreamingAssets/Begin_KeltPiano.mp4` に使っている素材です。作り方は [tools/intro-video/README.md](tools/intro-video/README.md) にあります。

| 素材 | ライセンス | 使い方 |
|---|---|---|
| BGM「[金木犀](https://opentracks.com/bgm/detail/2958)」（はつか、OpenTracks） | [OpenTracks 音源利用ライセンス](https://opentracks.com/help/articles/license/) | 動画の背景音楽。mp3 はこのリポジトリに入れない（曲だけの配布が禁止されているため） |
| [Yuji Syuku](https://github.com/Kinutafontfactory/Yuji)・[Shippori Mincho](https://github.com/fontdasu/ShipporiMincho) | SIL Open Font License 1.1 | 動画の中の文字。書体のファイルは入れていない |

## A MAZE. 応募用の映像と、フォークなしで遊べる版

使い方は [docs/amaze-2027.md](docs/amaze-2027.md) にあります。

| 素材 | ライセンス | 使い方 |
|---|---|---|
| [Dela Gothic One](https://github.com/syakuzen/DelaGothic)（artakana） | SIL Open Font License 1.1 | 画面の文字。英字と数字などに絞った物を `Assets/ArtisticResources/ThirdParty/artakana/` に入れた |
| 神の口・歯・舌・フォークの絵・月・空の模様 | 自作。計算だけで作った形とシェーダー | `Assets/Scripts/Amaze/`、`Assets/Prefabs/Amaze/` |
| 口の音と音楽 | 自作。計算だけで合成した音で、録音も音声合成サービスも使っていない | `Assets/Audio/Amaze/`。作るスクリプトは `tools/amaze-sound/` |
