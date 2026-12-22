# 見た目の方針と素材

ミニチュアの村の見た目と、素材をどこから持ってくるかの方針（#19）。シーンを作る人（#6、#115）は、まずここを読む。決まっていないことは「未決」と書き、どこで決めるかを付けた。

## 決めたこと

| 項目 | 方針 |
|---|---|
| トーン | **ローポリ**。素材は Quaternius を軸にする（パックどうしで色調・形がそろっている） |
| 神様の視点 | プレイヤーは、目の前のミニチュアの村を見下ろしながら、**周りを歩いて**届け先を選ぶ（README「体験のイメージ」） |
| 素材の調達 | **無料で再配布できる素材**（CC0・MIT）を使う。public リポジトリなので、Asset Store の素材など再配布できないものは入れない（[CONTRIBUTING 第 7 章](../CONTRIBUTING.md#5-外部素材)） |
| 素材の置き場所と一覧 | `Assets/ArtisticResources/ThirdParty/<提供元>/<パック名>/`。入れたものは [CREDITS.md](../CREDITS.md)、Quaternius の中身は [quaternius-assets.md](quaternius-assets.md) |

## 何にどの素材を使うか

| 映すもの | 素材 | 状態 |
|---|---|---|
| 建物（家・納屋・風車・井戸など） | Quaternius Medieval Village MegaKit、Farm Buildings。組み立て例は `House_Sample` Prefab | 入れた |
| 食べ物（お供え物・生まれる物） | Quaternius Ultimate Food Pack | 入れた |
| 動物（牛・羊など） | Quaternius Ultimate Animated Animals、Farm Animals | 入れた |
| 魚 | Quaternius Animated Fish Pack | 入れた |
| 村の村人 | 自作の和装の 4 人（[説明](villager-look.md)）。骨組みと動きは Quaternius Ultimate Animated Character Pack | 入れた |
| ほかのフィールドの村人 | Quaternius Ultimate Animated Character Pack（52 体、歩く・座る・物を運ぶなどのアニメーション付き） | 入れた |
| 川・海の水 | Uber Stylized Water（MIT、URP）。`Prefabs/Water Template/` のテンプレートから選ぶ。暗い色のもの以外は使いやすい | 入れた |
| 山・地面 | Unity の Terrain で作ります。山のフィールドで使っています | 入れた |
| 4 つのフィールドを載せる大地（岩の尾根・崖・松・鳥居・しめ縄） | 自作（[CREDITS.md](../CREDITS.md)）。`Assets/Prefabs/Land/Land.prefab` です | 入れた |
| 雲・食べ物を乗せる飛雲（[説明](food-launch.md)）・村の竹垣と門・失敗の墨と炎 | 自作（[CREDITS.md](../CREDITS.md)） | 入れた |
| 木 | `ThirdParty/appleTree.fbx`（リンゴの木） | 入れた |
| 巫女 | `ThirdParty/Miko-san.fbx`（#272） | 入れた |
| 人のアバター | 用意する案（素材は未定） | 案 |

### 重さについて
水はきちんと描くと重くなります。VR（Link）では 72 fps 以上を保ちます。
そのため、まず軽いテンプレート（Clear など）を試します。透過・反射・コースティクスを切った物です。足りなければ、そこに足します。

シーン全体の目安は、10〜30 万ポリゴン以下です。マテリアルは共通化して、20〜30 個以内にします。
どちらも一般的な値で、実測はしていません。

## 採用しなかった候補

| 候補 | 理由 |
|---|---|
| Low Poly Medieval Peasants（Asset Store） | Asset Store の素材は public リポジトリで再配布できない |
| Meshy で生成してリグを付ける | Quaternius のパックで足りた。AI 生成素材の規約も調べていない |
| KayKit Adventurers、100Avatars、Villager NPC（村人） | Quaternius のパックで足り、色調もそろう |
| PixelatedWater Shader（川） | 有料（最低 $2）で、ライセンスの記載がなく再配布できるか分からない |
| KayKit Medieval Hexagon（川・地形） | Terrain を使わない場合の候補。Terrain で作る案なので見送り |

## 未決（決める場所）

- 色数・ライティング・時間帯: 村を組むとき（#115）に、素材を並べて決める
- 木の素材: 村を組むとき（#115）
- 参考画像・ムードボードの置き場所: 必要になったら決める。それまでは Issue のコメントに貼る
