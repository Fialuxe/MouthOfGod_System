# 欲しい物の仕組みとフィールドの作り方

フィールド（村・海・山・草原）が物を欲しがり、届くと景色が戻る仕組みです。

- フィールドを作る人は、「フィールドの作り方」を読みます。コードは書きません。
- 場面のスクリプトを書く人は、「API 仕様」を読みます。

## 考え方

| 決めること | 決める所 |
|---|---|
| 何を欲しがるか。届いたら何が変わるか | フィールドの Prefab（`FieldStep`） |
| いつ欲しい物を出すか | `Flow` の場面のスクリプト |

2 つを分けているので、フィールドを直しても、場面のスクリプトは直さずに済みます。フィールドの状態は、物が出ているか消えているかで持ちます。番号や表では持ちません。

## フィールドの作り方

見本は、村の Prefab（`Assets/Prefabs/Village/Village.prefab`）です。部品ごとの細かい設定は [Assets/Scripts/Village/README.md](../Assets/Scripts/Village/README.md) に、フィールドごとの内容は [fields.md](fields.md) にあります。

```
Village                 ← FieldStages / DeliveryFx / DeliveryZone / Is Trigger の Collider
├─ 家・井戸・村人…      ← ステップに入れない物は、はじめからずっとあります
├─ StandArea            ← 体験者が立つ場所。シーンに置くこともできます
└─ Steps
   ├─ 1 Pumpkin         ← FieldStep
   │   └─ かぼちゃ・緑の木・直った家   ← このステップが済むと出ます
   └─ 2 Carrot …
```

1. 一番上に `FieldStages` を付け、**Field Id** に `village`・`mountain`・`sea`・`grassland` のどれかを入れます。
2. 一番上に `DeliveryFx` を付け、**Reactions** に `Assets/Data/DeliveryReactions.asset` を入れます。
3. 一番上に Collider を付けて **Is Trigger** を入れ、`DeliveryZone` を付けます。ここに落ちた食べ物が、このフィールドに届きます。
4. `Steps` の下に、欲しい物 1 つにつき 1 つ、`FieldStep` を付けた空のオブジェクトを並べます。

   | 欄 | 入れる物 |
   |---|---|
   | **Wanted Food** | 欲しい食べ物の Prefab（`Assets/Prefabs/Food/`） |
   | **Helped** | このステップで助かる村人。1 人目が絵馬を掲げます |
   | **Hide When Done** | 済んだら消える物（枯れた木など） |
   | **Pop In** | 出る物を「ぽんっ」と大きくするか |
   | **On Done** | 済んだときに、ほかに呼ぶ物 |

5. 済んだときに出てほしい物を、そのステップの子に入れます。
6. 体験者が立つ床に、`StandArea` を置きます。

そのフィールドの前で食べ物が生まれるかは、食べ物の側が決めます。食べ物の `FoodItem` の **Births** に、フィールドと食感の組を入れます（[Food の README](../Assets/Scripts/Food/README.md)）。

### 決まり

- 戻るのは、欲しがられていた物が届いたときだけです。1 回届くと、1 ステップ戻ります。
- 欲しい物を出す順は、`FieldStages` の **Request Order** で選びます。`InOrder` は並び順、`Random` はまだのステップからランダムです。
- 同時に出せる数は、**Max Open Requests** で決めます。はじめは 2 です。
- `FieldStep` の中に、別の `FieldStep` を入れません。
- ステップの子と **Hide When Done** の物は、`FieldStages` が出し入れします。ほかのスクリプトから `SetActive` しません。次に見た目を写し直すときに、元に戻されます。
- Terrain の機能で塗った木や草は、ステップで出し入れできません。変わる物は、普通のオブジェクトとして置きます。

### 1 人で確かめる

Play 中に `FieldStages` を右クリックし、メニューを選びます。

| メニュー | すること |
|---|---|
| Open Next Want | 次の欲しい物を出します。Console に `wants` と出ます |
| Deliver Wanted Food | 出ている欲しい物が、届いたことにします |
| Complete Next Step | 欲しい物を出さずに、次のステップを済ませます |
| Restart | はじめに戻します |

## API 仕様

正しい約束は `Assets/Scripts/Core/IFieldRequests.cs` のコメントにあります。形を変えると、使う側すべてに影響します。変えるときは、別の PR にします。

### `IFieldRequests`（Core）

食べ物は、名前ではなく元の Prefab で指します。

| メンバー | すること |
|---|---|
| `Field` | このフィールドの ID です |
| `IsOpen` | 欲しい物が 1 つ以上出ているかです |
| `CanOpen` | 次の欲しい物を出せるかです |
| `Open()` | 次の欲しい物を出します。出せなければ false を返します |
| `Open(food)` | その食べ物を欲しがるステップを、並び順によらず出します。欲しがるはずの村人が倒れていたら、起こしてから出します |
| `Receive(food)` | 物が届いたことを伝えます。何が届いても呼びます。何だったかを返します |
| `Expire()` | 出ている欲しい物を、届かないまま終えます |
| `Restart()` | はじめに戻します |
| `Received` | 物が届くたびに 1 回出ます |

届いた物は、次の 3 つに分かれます（`Delivered.Kind`）。

| `DeliveryKind` | 意味 | フィールド |
|---|---|---|
| `Requested` | 欲しがっていた物 | 1 ステップ戻ります |
| `Own` | このフィールドの物だが、いまは欲しがっていない | 戻りません |
| `Foreign` | このフィールドの物ではない | 戻りません |

- 欲しがっていた物が届くと、見た目が変わり、絵馬が閉じ、`Received`、`StepDone`（`FieldStages`）の順に進みます。知らせを受けてすぐ `Open` を呼んでかまいません。
- 頼まれていない物が届くと、落ちた所にいちばん近い、困っている村人が反応します。倒れた村人のステップは、欲しい物として出なくなります。見せ方は [wrong-food-effects.md](wrong-food-effects.md) にあります。

### 場面のスクリプトから使う

`Flow` の `Field` が、`IFieldRequests` を短く呼べるようにしています。

```csharp
Field sea = Field.Get("sea");
sea.Want(fishPrefab);   // 魚を欲しがらせます
sea.Glow(true);         // 来てほしい場所を光らせます
sea.Footprint(true);    // 立つ場所に足あとを出します

foreach (Field field in Field.All) field.WantAll(); // 出せるだけ、欲しい物を出します
```

届いた物は、`FoodWatch` で待ちます。場面のはじめに作ると、待っていない間に届いた物も数えられます。使い方の例は `Flow/Chapters/MainGame.cs` と `Tutorial4Deliver.cs` にあります。

### フィールドの仕組みを自分で作る

ステップでは表せない戻り方にしたいときは、`IFieldRequests` を自分で実装します。`OnEnable` で `Fields.Register(this)`、`OnDisable` で `Fields.Unregister(this)` を呼びます。ただし、`Field.Glow` と `IsAllAnswered` は `FieldStages` だけに効きます。
