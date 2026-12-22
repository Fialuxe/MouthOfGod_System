# Device

触感デバイスの入力を、ゲームが使える形（`IDevice` のイベント）にします。いまあるのは、デバイスなしで動かす `MockDevice` だけです。

状態: 案。割り当てと切替間隔は暫定です。実機との通信は、下の「実機のデバイス」にあります。

担当: （未定）

Meta Quest のコントローラだけで、「噛む → 食感が変わる → 決定」を試せます。ゲームパッドとキーボードでも試せます。ゲーム側は `IDevice` を見ています。そのため、実機ができたら差し替えるだけで済みます。

## 部品

| 部品 | 付ける所 | 役割 |
|---|---|---|
| `MockDevice`（`MonoBehaviour`、`IDevice`） | 自動で用意されます。シーンに置いてもかまいません | キー入力を `Bitten` / `TextureChanged(TextureId)` / `Confirmed(TextureId)` に変えます。有効になると `Devices` に登録します。入力は新 Input System の `InputAction` だけで読みます。Quest の入力は `<XRController>{RightHand}` です |
| `MockDeviceLogic` | （コードの中で使います） | 入力にも Unity にも依存しない中身です。経過時間に応じた食感の切替と、決定を扱います |
| `MockDeviceModel` | 棒の見た目 | 棒の見た目を出します。`Show Label` を入れると、先端に食感の名前と内容量（%）も出ます。握ると手に付く動きも扱います。この動きは見た目だけです |
| `MockInputMode` | `MockDevice` の Input Mode | 操作のしかたです。Any（手とコントローラのどちらでも）、Hand（両手のハンドトラッキング）、RightController（右コントローラ 1 本）から選びます。キーボードとゲームパッドは、どのモードでも効きます。表は [docs/device-mock.md](../../../docs/device-mock.md) にあります |

## 実機のデバイス

実機は、Arduino がモーターで内容量（%）を動かして、触感を作ります。噛んだことは、デバイスでは検知できません。噛む操作と、決定の操作は、これまでどおり `MockDevice` が受けます。

| 部品 | 役割 |
|---|---|
| `DeviceActuator`（`MonoBehaviour`） | リグのデバイスの食感の知らせを受けて、食感ごとの内容量を、実機へ指令します。実機の確定ボタンは、`MockDevice.PressConfirm` で決定として届けます。Windows のエディタとアプリでは、Play すると自動で用意されます |
| `SerialLink`（内部） | シリアルの読み書きと、ポートの自動検出・再接続です。別のスレッドで動きます。Windows の API を直接呼ぶので、.NET の設定は変えなくてかまいません |
| `DeviceProtocol`（内部） | 通信の行の組み立てと読み取りです。通信にも Unity にも依存しません |

通信の約束、配線、設定、試し方は、[docs/device-protocol.md](../../../docs/device-protocol.md) にあります。Arduino のスケッチは、[Arduino/MouthOfGodDevice/](../../../Arduino/MouthOfGodDevice/MouthOfGodDevice.ino) です。

`IDevice` の中身と、使う側の受け取り方（`Devices.WhenReady`）は、[Core/README.md](../Core/README.md) にあります。

Inspector で変えられる値は次のとおりです。

| 項目 | 既定 | 意味 |
|---|---|---|
| `textureIds` | `placeholder-a` 〜 `placeholder-f`（6 つ） | 本編で、噛んでいる間に切り替わる食感 ID です。チュートリアルでは、各段が `UseTextures` で数を絞ります。いまはプレースホルダーです。実際の ID に差し替えます。どの食べ物が生まれるかは、立つ場所との組で決まります。割り当ては、食べ物の Prefab の `FoodItem` にあります |
| `switchIntervalSeconds` | 1.5 | 本編で、食感が切り替わる間隔（秒）です。最小値は 0.05 秒です。チュートリアルの間隔は、各段の Texture Seconds にあります |
| `biteAction` | Quest 右トリガー / Space / ゲームパッド A | フォークを口に入れずに試すときの、噛む操作（`InputAction`）です。Inspector でバインドを変えられます |
| `confirmAction` | Quest 右 A ボタン / 左手のつまみ / Enter / ゲームパッド Start | 決定操作です（同上） |

## ほかの機能とのつなぎ方

Play すると、Mock は自動で用意されます。ビルドでも同じです。ただし、実機のデバイスが `Devices` に登録済みなら作りません。自動で作った Mock は、シーンが変わっても残ります。

そのため実機（#47）は、通信がつながる前に登録します。`Awake` か `OnEnable` で `Devices.Register` を呼びます。`Start` や接続後に登録すると、Mock が先に登録されてしまいます。

スクリプトからは、`MockDevice.GetOrCreate()` で作れます。次の順に探して使います。

1. シーンに置いたもの
2. Prefab（`Assets/Prefabs/Device/MockDevice.prefab`）
3. 既定の操作割り当てで作ったもの

Prefab は、メニュー **MouthOfGod > Device > Create MockDevice Prefab** で作れます（`Editor/MockDevicePrefabGenerator.cs`）。既定の設定で作ります。既にあれば上書きしません。

## キー操作（暫定）

| キー | 動作 |
|---|---|
| 雲の付いたフォークを口に入れる。または、右トリガー(Quest) / A / Space を押す | 噛み始めます。まず `Bitten` を出します。続けて、いまの食感の `TextureChanged` をすぐ出します。始まる食感と回る向きは、ランダムです |
| 同上を押し続ける | 間隔ごとに、並びの隣の食感へ切り替わります。端の次は、反対の端に移ります |
| 口から出す、決定する。または、同上を離す | 噛むのをやめ、切替が止まります |
| 右 A ボタン(Quest) / 左手のつまみ / Start / Enter | 決定します。いまの食感を付けて `Confirmed` を出します。噛んでいなくても出ます。噛む前なら、空の ID を付けます。離した後なら、最後の食感を付けます |

- キャンセルはありません。決定はボタン操作で行います。
- 食感 ID が空欄なら、通知しません。

デバイスなしで試す手順は、[docs/device-mock.md](../../../docs/device-mock.md) にあります。

## テスト

`Tests/` に EditMode のテスト（`MouthOfGod.Device.Tests`）があります。主に `MockDeviceLogic` を確かめます。
