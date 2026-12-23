using UnityEngine;

namespace MouthOfGod.Village
{
    /// <summary>いま使う失敗の見せ方を決めます。どのフィールドも、ここを読みます。</summary>
    /// <remarks>
    /// 強い順に、<see cref="Chosen"/>（撮影する人が選んだ物）、<see cref="ForChapter"/>（場面が決めた物）、
    /// <see cref="Standard"/>（どちらも無いときの物）です。
    /// </remarks>
    public static class WrongFoodReactions
    {
        /// <summary>本編の見せ方です。食べ物が燃え尽き、村人が倒れたままになります。</summary>
        public const WrongFoodReaction Standard = WrongFoodReaction.Fire | WrongFoodReaction.Collapse;

        /// <summary>撮影する人が選んだ見せ方です。<see langword="null"/> なら選んでいません。場面が変わっても残ります。</summary>
        public static WrongFoodReaction? Chosen { get; set; }

        /// <summary>いまの場面が決めた見せ方です。場面は、終わるときに <see langword="null"/> に戻します。</summary>
        public static WrongFoodReaction? ForChapter { get; set; }

        public static WrongFoodReaction Current => Chosen ?? ForChapter ?? Standard;

        // Domain Reload を切っていると static が残るので、Play のたびに戻します。
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnPlay()
        {
            Chosen = null;
            ForChapter = null;
        }
    }
}
