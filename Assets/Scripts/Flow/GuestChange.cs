using System;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// 体験が終わったあと、ヘッドセットをかぶっている人が次の人に替わったかを決めます。
    /// </summary>
    /// <remarks>
    /// 外してすぐかぶり直した人は、同じ人とみなします。位置を直しただけで最初に戻らないようにするためです。
    /// 時刻は呼ぶ側が渡します。アプリが止まっている間は、Unity の時間が進まないためです。
    /// </remarks>
    public sealed class GuestChange
    {
        public enum Step
        {
            /// <summary>同じ人がかぶっているか、外してからまだ短い間です。</summary>
            SameGuest,

            /// <summary>前の人は帰りました。次の人を待っています。</summary>
            WaitingForNextGuest,

            /// <summary>次の人がかぶりました。</summary>
            NextGuestArrived,
        }

        readonly float _awaySeconds;
        DateTime? _removedAt;

        /// <param name="awaySeconds">外してから、次の人に替わったとみなすまでの秒数です。</param>
        public GuestChange(float awaySeconds) => _awaySeconds = awaySeconds;

        /// <summary>いまの様子を伝えます。毎フレームと、アプリが止まるときに呼びます。</summary>
        /// <param name="isWorn">かぶっているかです。調べられないときは <see langword="null"/> で、何も変わりません。</param>
        /// <param name="now">いまの時刻です。</param>
        public Step Observe(bool? isWorn, DateTime now)
        {
            if (isWorn == false) _removedAt ??= now;
            if (_removedAt == null) return Step.SameGuest;
            bool isPreviousGuestGone = (now - _removedAt.Value).TotalSeconds >= _awaySeconds;
            if (isWorn != true) return isPreviousGuestGone ? Step.WaitingForNextGuest : Step.SameGuest;
            if (isPreviousGuestGone) return Step.NextGuestArrived;
            _removedAt = null;
            return Step.SameGuest;
        }
    }
}
