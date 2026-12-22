using System;

namespace MouthOfGod.Village
{
    /// <summary>頼まれていない物が届いたときの、失敗の見せ方です。組み合わせて使えます。</summary>
    [Flags]
    public enum WrongFoodReaction
    {
        /// <summary>何も見せません。音も鳴らさず、村人も驚きません。だれも頼んでいない練習で使います。</summary>
        None = 0,

        /// <summary>食べ物が墨になって弾けます。</summary>
        Particles = 1,

        /// <summary>食べ物が燃え尽きます。</summary>
        Fire = 2,

        /// <summary>いちばん近い、困っている村人が倒れます。</summary>
        Collapse = 4,
    }
}
