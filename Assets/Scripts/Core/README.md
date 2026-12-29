# Core

全体で共有する、小さな基盤です。ほかの機能に依存しません。決めた経緯は [docs/decisions.md](../../../docs/decisions.md) にあります。

| 型 | 役割 |
|---|---|
| `PlayerRig` | 体験者のリグです。頭・口・デバイス・フォーク・食べ物を生む所を持ちます |
| `IDevice` | 触感デバイスの入力です。実装は Device の `MockDevice` です |
| `IFork` | 体験者が持つフォークです。実装は Fork の `ForkTip` です |
| `IFoodSpawner` | 食べ物を生む所です。実装は Food の `FoodSpawner` です |
| `IFoodItem` | 食べ物が持つ「どの食べ物か」の情報です。実装は Food の `FoodItem` です |
| `IFieldRequests` | フィールド 1 つの欲しい物です。実装は Village の `FieldStages` です。約束は [docs/requests.md](../../../docs/requests.md) にあります |
| `Fields` | いまシーンにあるフィールドの掲示板です（`All`・`Added`・`Removed`・`Find`）。フィールドは、有効になると自分で登録します |
| `Standing` | 体験者がいま前に立っているフィールドです（`Field`・`Changed`）。Village の `StandArea` が入れます |
| `TextureId` / `FieldId` / `PhaseId` | 文字列を包んだ ID です。大文字と小文字を区別します。`null` と空文字は、どちらも空の ID です |
| `Spawned` / `Delivered` / `DeliveryKind` | イベントで運ぶ中身です |
| `ShaderWarmUp` | シェーダーを先に準備します。使い方は [docs/shader-warm-up.md](../../../docs/shader-warm-up.md) にあります |

食べ物には ID がありません。元の Prefab で指します。

## デバイスの入力を受け取る

リグの中の部品は、親のリグから受け取ります。リグの外の部品は、`PlayerRig.Current` を使います。

```csharp
using MouthOfGod.Core;
using UnityEngine;

public sealed class ConfirmLogger : MonoBehaviour
{
    IDevice _device;

    void OnEnable()
    {
        _device = PlayerRig.Of(this)?.Device;
        if (_device != null) _device.Confirmed += Device_Confirmed;
    }

    void OnDisable()
    {
        if (_device != null) _device.Confirmed -= Device_Confirmed;
        _device = null;
    }

    void Device_Confirmed(TextureId texture)
    {
        if (texture.IsEmpty) return; // 噛む前に決定しました
        Debug.Log(texture);
    }
}
```

イベントの順番と意味は、各 interface のコメントにあります。どれもメインスレッドで出ます。
