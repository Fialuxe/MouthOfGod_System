# 設計方針

機能どうしのつなぎ方と、避けることを書きます。スクリプトの置き場所と書き方は [CONTRIBUTING「スクリプト」](../CONTRIBUTING.md#4-スクリプト) に、フォルダごとの役割は [Assets/Scripts/README.md](../Assets/Scripts/README.md) にあります。決めた理由と採らなかった案は、[決めたことの記録](decisions.md) に残しています。

## 方針

**各機能は、自分の振る舞いを自分で持ちます。体験の流れは、`Flow` の場面のスクリプトだけが書きます。機能どうしは、互いを知りません。**

## 1. 機能と依存の向き

```
Core        ID、interface、イベントの中身、体験者のリグ。ほかの機能に依存しません
 ↑
Device      触感デバイス（実機と Mock）
Tracking    AprilTag と、手に持った物の位置
Fork        雲と、フォークの先の判定
Food        食感から食べ物を選び、生んで飛ばす
Village     フィールド、村人、届いたかの判定
Miko        巫女の声・字幕・動き
Tutorial    部屋の戸、掛け軸、霞などの舞台の部品
 ↑
Flow        体験の流れ。すべての機能を呼べます
```

- `Device` から `Tutorial` までの機能が参照してよいのは、自分と `Core` だけです。
- `Flow` だけは、どの機能の部品も直接呼べます。
- `DevTools` は、Quest なしで試すための道具です。展示では使いません。調べるために、`Food` と `Village` を参照しています。
- 決まりを破ると、PR に警告が出ます（`.github/scripts/check_coupling.py`）。警告だけで、止めません。asmdef では区切っていません。

## 2. 機能どうしのつなぎ方

相手は、次の 3 か所から受け取ります。相手のクラスの名前は使いません。

| 受け取る所 | 渡す物 |
|---|---|
| `PlayerRig`（`Core`） | 体験者の頭・口・デバイス（`IDevice`）・フォーク（`IFork`）・食べ物を生む所（`IFoodSpawner`） |
| `Fields`（`Core`） | いまシーンにあるフィールド（`IFieldRequests`）。フィールドは、自分で登録します |
| `Standing`（`Core`） | 体験者がいま前に立っているフィールドの ID |

- リグの中の部品は、`PlayerRig.Of(this)` で自分の親のリグを引きます。リグの外からは、`PlayerRig.Current` を使います。
- 有効なリグは、いつも 1 つだけです。Quest 用と PC 用のリグが、`Main.unity` に 1 つずつあります。
- static の値は、Play のたびに空に戻します（`RuntimeInitializeOnLoadMethod`）。
- イベントの通り道を 1 つにまとめる仕組み（イベントバス）は置きません。流れを追えなくなるためです。

### 1 回届けるまで

```
Flow            フィールドに、欲しい物を出させる（IFieldRequests.Open）
Fork            雲を刺し、口に入れる（IFork.Pierced / MouthEntered）
Device          食感が変わり、決定する（IDevice.TextureChanged / Confirmed）
Food            Standing.Field と食感から食べ物を選び、口から抜いたときに生む（IFoodSpawner.Spawned）
Village         落ちた所のフィールドが受け取る（IFieldRequests.Receive → Received）
Flow            Received を数えて、点数と次の欲しい物を決める
```

欲しい物の約束は [requests.md](requests.md) にあります。

## 3. 体験の流れを書く所

| 部品 | 受け持ち |
|---|---|
| `TutorialHandler` | 進行役です。舞台ごとに、並べた場面を上から順に流します。飛ばす・やり直す・舞台を行き来する操作も受けます |
| `Stage` | 舞台 1 つです。チュートリアルの部屋と本編の 2 つがあります。子に並べた場面を持ちます |
| `Chapter` | 場面 1 つの土台です。継いで `Run()` を書きます |
| `TutorialChapter` | チュートリアルの場面の土台です。催促や食感の設定を持ちます |

- 場面を足すときは、`Assets/Scripts/Flow/Chapters/` に `Chapter` を継いだスクリプトを 1 つ作り、`Stage` の子に置きます。`TutorialHandler` は直しません。
- 場面のスクリプトは、上から読むと体験の順番になるように、`await` で書きます。例: `await Miko.Say(...)`、`await Player.StandAt("sea")`。
- 場面は、ほかの場面を知りません。次の場面に伝えたいことがあれば、`Memory` に名前を足します。
- 1 つの場面が例外で壊れても、体験は次の場面へ進みます。
- 場面には打ち切りの時間があります（**Give Up Seconds**）。展示で止まらないようにするためです。

シーンは `Main.unity` と `Tutorial.unity` の 2 つです。つなぎ方は [tutorial-room.md](tutorial-room.md) にあります。

## 4. 同じファイルを取り合わない

`.unity`・`.prefab`・`.asset` は、Git でほとんどマージできません。2 人が別々に触ると、片方を捨てることになります。

- **食べ物は、1 つ 1 Prefab です。** どのフィールドで、どの食感のときに生まれるかは、食べ物の `FoodItem` が持ちます。全員で触る対応表は作りません。
- **フィールドは、1 つ 1 Prefab です。** 欲しい物と戻り方は、その中の `FieldStep` が持ちます。
- **場面は、1 つ 1 スクリプトです。**
- 共有シーンは、Scene Fusion のセッションの中だけで編集します。手順は [scene-fusion.md](scene-fusion.md) にあります。
- PR が同じファイルでぶつかったら、分け方を見直します。

### `switch` で分けるか、ファイルを分けるか

小さいうちは `switch` でかまいません。次のどれかになったら、ファイルを分けます。

- 1 つの `case` が長くなった。または、種類ごとに自分の状態（タイマーなど）を持ち始めた。
- 複数の人が、同じ `switch` に別々の `case` を足すようになった。
- `switch` が複数の場所に散らばり、種類を 1 つ足すたびに何か所も直すようになった。

## 5. デバイスとの通信

- ゲームが見るのは `IDevice` だけです。相手が Mock か実機かは知りません。内容量（%）やパターン番号は、`Device` の中に閉じます。
- 通信は 3 つの層に分けます。`SerialLink` は行の送受信だけ、`DeviceProtocol` は行の組み立てと読み取りだけ、`DeviceActuator` は食感から内容量への変換を受け持ちます。
- ポートは自動で探し、切れたらつなぎ直します。

この分け方は、旧プロジェクト [MealBeBack](https://github.com/Fialuxe/MealBeBack) の反省から決めました。通信のクラスがゲームの状態を持つこと、ポート名を固定すること、駆動中に次の指令を送ることを避けています。通信の約束は [device-protocol.md](device-protocol.md) にあります。

## 6. 避けること

| 避けること | なぜ困るか | 代わりに |
|---|---|---|
| 全部を持つ `GameManager` を作る | 全員が同じファイルを触り、1 か所の変更が全体を壊します | 流れは場面ごとのスクリプトに、振る舞いは各機能に分けます |
| 場面ごとの違いを、共通の部品の `if` で分ける | 場面を足すたびに共通の部品を直し、ほかの場面を壊します | 場面のスクリプトから、してほしいことを呼びます |
| 機能が、別の機能のクラスを直接呼ぶ | 片方だけを直せなくなります | `Core` の interface かイベントを使います |
| 食感・食べ物・フィールドを `enum` にする | 足すたびに `Core` を直すことになります | 食感とフィールドは文字列の ID、食べ物は Prefab で指します |
| `GameObject.Find` で相手を探す | どこから使われているかを追えません | `PlayerRig`・`Fields`・`Standing` から受け取ります |
| しきい値やポート名をコードに埋め込む | 調整のたびにコードを直すことになります | Inspector か `Assets/Data/` のアセットから渡します |
| `.prefab` や `.asset` の中身を、AI が文字として書く | 参照が壊れても気づきにくくなります | 人が Unity で作ります。または、一度だけ使うエディタのメニューで作り、使ったら消します |

## 7. レビューで見ること

- [ ] 共有シーンの変更は、Scene Fusion のセッションの中で行い、ホストがコミットしたものか
- [ ] 別の人が作業中の Prefab やデータを触っていないか
- [ ] 機能どうしが直接参照していないか
- [ ] 調整する値が、Inspector かアセットに出ているか
- [ ] デバイスも Quest もない状態で試せるか
- [ ] Play の前に、手でつなぐ作業が残っていないか
- [ ] static の値が、Play のたびに空に戻るか
- [ ] public が必要な分だけか
