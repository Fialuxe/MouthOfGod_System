# Food

デバイスで決定した食感から食べ物を選び、口から生んで、前へ飛ばします。フォークを口に入れたまま決定したときは、口から抜いたときに生みます。

## 部品

| 部品 | 付ける所 | 役割 |
|---|---|---|
| `FoodSpawner` | 体験者のリグ | 立っている場所と食感から、一覧（**Foods**）の食べ物を選んで生みます |
| `FoodItem` | 食べ物の Prefab の一番上 | 生まれる条件、絵馬に出す絵、届いたときの巫女の言葉を持ちます |
| `FoodFlight` | （`FoodSpawner` が、生んだ食べ物に付けます） | 口の前でゆっくり見せてから、加速して飛ばします。値は `Assets/Data/FoodLaunchSettings.asset` で直します。理由は [docs/food-launch.md](../../../docs/food-launch.md) にあります |
| `FoodCloud` | 雲の Prefab（`Assets/Prefabs/Effects/FoodCloud`）の一番上 | 食べ物を乗せる雲です。飛ぶと破れ、尾だけが付いていきます |
| `SpawnFx` | `FoodSpawner` と同じオブジェクト | 食べ物が出るときの、雲と音を出します |
| `FoodShadow` | チュートリアルのシーン | 口に入れている間、いまの食感で生まれる食べ物の影を、霞に映します |

## どの食べ物が生まれるか

条件は、食べ物の `FoodItem` の **Births** に、フィールドと食感の組で入れます。`FoodSpawner` は、次の順に選びます。

1. 場面のスクリプトが、その場面の間だけ決めた対応（`Foods.Override`）
2. いま立っているフィールドと、食感が合う食べ物
3. フィールドが空の条件で、食感が合う食べ物。どこに立っていても生まれます

どれにも合わなければ、何も生まれません。食感 a〜f は、小さい物から大きい物の順に割り当てます。

## 食べ物を足す

1. `Assets/Prefabs/Food/` に Prefab を作ります。一番上に Rigidbody と Collider を付けます。
2. 一番上に `FoodItem` を付け、**Births** にフィールドの ID と食感の ID を入れます。
3. Project で Prefab を選び、右クリックの **MouthOfGod > Food > Generate Icon From Selected** で、絵馬に出す絵を作ります。まとめて作るときは、メニューの **MouthOfGod > Food > Generate Icons** を使います。
4. できた絵が、`FoodItem` の **Icon** に入っているかを確かめます。
5. `QuestRig.prefab` と `DesktopRig.prefab` の `FoodSpawner` の **Foods** に、作った Prefab を足します。

## ほかの機能とのつなぎ方

- 参照するのは Core だけです。
- どのフィールドに届いたかは、落ちた所の `DeliveryZone`（Village）が決めます。
- `Preview(TextureId)` を使うと、生まずに、その食感で生まれる食べ物を引けます。
