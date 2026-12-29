# Scripts

スクリプトは、機能ごとのフォルダに置きます。置き場所と書き方の決まりは [CONTRIBUTING「スクリプト」](../../CONTRIBUTING.md#4-スクリプト) に、機能どうしのつなぎ方は [docs/architecture.md](../../docs/architecture.md) にあります。

| フォルダ | 役割 | 説明 |
|---|---|---|
| `Core/` | 全体で共有する ID・interface・体験者のリグ。ほかのフォルダに依存しません | [README](Core/README.md) |
| `Flow/` | 体験の流れ。場面のスクリプトと、そこから各機能を呼ぶ入口 | 下の「場面のスクリプト」 |
| `Device/` | 触感デバイス。実機（Arduino）への指令と、Mock | [README](Device/README.md) |
| `Fork/` | 刺せる雲と、フォークの先の判定 | [README](Fork/README.md) |
| `Food/` | 食感から食べ物を選び、生んで飛ばします | [README](Food/README.md) |
| `Village/` | フィールド・村人・届いたかの判定・失敗の見せ方 | [README](Village/README.md) |
| `Miko/` | 巫女の声・字幕・表情・動き | [README](Miko/README.md) |
| `Tutorial/` | 舞台の部品。障子、掛け軸、床、動画の画面、霞 | [tutorial-room.md](../../docs/tutorial-room.md) |
| `Tracking/` | AprilTag と、手に持った物の位置 | [README](Tracking/README.md) |
| `DevTools/` | Quest なしで試すための道具。展示では使いません | [README](DevTools/README.md) |

フォルダを増やしたら、この表に 1 行足します。

## 場面のスクリプト（`Flow/`）

体験の流れは、`Flow/Chapters/` に場面ごとに 1 つずつ書きます。

| 舞台 | 場面（上から順に流れます） |
|---|---|
| チュートリアル（`Tutorial.unity`） | `Prologue`、`Introduction`、`Tutorial1Fork`、`Tutorial2Spawn`、`Tutorial3Recognize`、`Tutorial4Deliver` |
| 本編（`Main.unity`） | `MainGame`、`Ending` |

場面から各機能を呼ぶときは、次の入口を使います。

| 入口 | できること |
|---|---|
| `Miko` | 話す、移動する、指さす、表情を変える |
| `Player` | 刺す・口に入れる・決定する・立つ・届けるのを待つ |
| `Field` | 欲しい物を出す、光らせる、足あとを出す |
| `Clouds` | 雲を光らせる、寄せる、隠す |
| `Textures` | 出す食感の種類と、変わる間隔を決める |
| `Foods` | 生まれる食べ物を、場面の間だけ決め直す |
| `FoodWatch` | 生まれた物と届いた物を、場面の間ずっと覚えておく |
| `Video` | 動画を流す |
| `Wait` | 秒数や条件を待つ |

`async` で書くので、上から読むと体験の順番になります。

```csharp
public sealed class GoToSea : Chapter
{
    protected override async Awaitable Run()
    {
        await Miko.Say("Now, go to the sea.");
        Field.Get("sea").Footprint(true);
        await Player.StandAt("sea", timeout: 20f);
    }
}
```

書いた場面は、`Stage` の子のオブジェクトに付けます。待つときは、展示で止まらないように、時間切れを決めます。

## よくある作業

| やりたいこと | 触る所 |
|---|---|
| 食べ物を足す | `Assets/Prefabs/Food/` に Prefab を作り、リグの `FoodSpawner` の一覧に足します（[Food](Food/README.md)） |
| フィールドを直す | そのフィールドの Prefab だけです。コードは書きません（[docs/requests.md](../../docs/requests.md)） |
| セリフを直す | 場面のスクリプトの文と、場面のオブジェクトに入れた声です（[docs/tutorial-lines.md](../../docs/tutorial-lines.md)） |
| 本編の長さを変える | `Main.unity` の `MainGame` の **Seconds** です |
| Quest なしで試す | PC 用のリグに切り替えます（[DevTools](DevTools/README.md)） |
