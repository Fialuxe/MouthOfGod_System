using UnityEngine;

namespace MouthOfGod.Core
{
    /// <summary>
    /// 食べ物が持つ「どの食べ物か」の情報です。
    /// 実装は Food の FoodItem で、食べ物の Prefab に付いています。
    /// </summary>
    /// <remarks>
    /// 同じ食べ物かどうかは、名前ではなく <see cref="Kind"/> で比べます。
    /// 生まれた食べ物も、Prefab そのものも、同じ Prefab を返します。
    /// </remarks>
    public interface IFoodItem
    {
        /// <summary>この食べ物の元の Prefab です。</summary>
        GameObject Kind { get; }

        /// <summary>吹き出しに出す絵です。無ければ <see langword="null"/> です。</summary>
        Texture2D Icon { get; }

        /// <summary>
        /// 口から出て、まだどこにも着いていない間は <see langword="true"/> です。
        /// </summary>
        /// <remarks>
        /// 奥へ飛ばした食べ物は、手前のフィールドの上を通ります。
        /// 届け先を決める側は、この間の食べ物を届いたことにしません。
        /// </remarks>
        bool IsFlying { get; }
    }
}
