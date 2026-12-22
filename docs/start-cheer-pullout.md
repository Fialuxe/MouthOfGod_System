# 本編の始まり・正解の演出・フォークを抜く動作（作業の途中です）

この文書は、4 つの直しの、いまの状態と残りを書いたものです。まだ完成していません。

## 入っているもの

- **フォークを抜いて出す:** フォークを口に入れたまま決定すると、食べ物は待ちます。口から抜いたときに飛び出します。抜かなくても 3 秒で飛び出します。値は `Assets/Data/FoodLaunchSettings.asset` にあります。
- **本編の始まり:** 巫女のひと言、点数の板、拍子木、太鼓の順に進みます。時計は太鼓で動き始めます。値は `Assets/Resources/MainOpeningSettings.asset` にあります。
- **正解の演出:** 金の輪が広がり、花が咲き、花びらが舞います。素材は `Assets/Prefabs/Effects/HelpedVillagerBlossom.prefab` です。形と色は `tools/blossom/` のスクリプトで作りました。
- **軽量化:** 村人の色の画像 2 枚を圧縮する設定にしました。

## 確かめたもの

エディタの自動プレイで、本編の始まりから正解の演出まで通りました。フォークを抜く動作と、チュートリアルの通しは未確認です。Quest での見え方と重さも未確認です。

## 残り

- 影の設定を軽くします。候補は、距離 8 m・2 段です。描画の回数は、エディタの測定で 6,748 回から 5,402 回に減りました。
- 抜く動作の試験を作り、チュートリアルを通しで試します。
- 圧縮した画像の色が変わっていないかを、画像で確かめます。
- 実装後の敵対的検討を行い、結果をこの文書に書きます。
- `CREDITS.md`、`docs/tutorial-lines.md`、`docs/village.md`、各 README を合わせます。

## 作り直しが要る声

次の 7 本は、いま無音の仮ファイルです。`Assets/Audio/Voices/Miko/` の同じ名前のファイルに上書きすると鳴ります。

| ファイル | 文 |
|---|---|
| `Name_Apple.mp3` | That is how the apple feels. |
| `Name_Chestnut.mp3` | That is how the chestnut feels. |
| `Name_Mushroom.mp3` | That is how the mushroom feels. |
| `Name_HereCarrot.mp3` | Here, that feel becomes the carrot. |
| `Name_HereFish.mp3` | Here, that feel becomes the fish. |
| `Common_PullOut.mp3` | Now, pull it out! |
| `Main_Opening.mp3` | The village still suffers. Now, help them all! |
