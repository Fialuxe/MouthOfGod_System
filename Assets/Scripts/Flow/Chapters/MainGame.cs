using System.Collections.Generic;
using MouthOfGod.Food;
using MouthOfGod.Village;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>本編です。どのフィールドにも欲しい物を出し、届けた数と点数を数えます。</summary>
    /// <remarks>
    /// はじめに、始まりの合図を入れます。巫女のひと言のあと、拍子木に合わせて、場所ごとに欲しい物が出ます。
    /// 時計は、合図の終わりの太鼓で動き始めます。合図の長さと声は <see cref="MainOpeningSettings"/> で決めます。
    /// 制限時間が過ぎるか、欲しい物が 1 つも残らなくなると終わります。
    /// どちらで終わったかは <see cref="End"/> に残ります。
    /// 欲しがられていた物を届けると、100 点です。続けて届けると倍率が上がり、最大 3 倍です。
    /// 欲しがられていない物を届けると、続けた数が 0 に戻ります。点は引きません。
    /// </remarks>
    public sealed class MainGame : Chapter
    {
        [Tooltip("本編の制限時間です。単位は秒です。")]
        [SerializeField, Min(1f)] float seconds = 120f;

        [Tooltip("欲しい物が 1 つも残らなくなってから、本編を終えるまでの秒数です。最後の村人が助かる所を見せます。短くすると、村人が立ち上がる前に結果が出ます。")]
        [SerializeField, Min(0f)] float lastWishSeconds = 2.5f;

        [Tooltip("残り時間と点数を出す表示です。空なら出しません。")]
        [SerializeField] ScoreBoard scoreBoard;

        const int PointsPerWish = 100;
        const int MaxStreakMultiplier = 3;
        const float BoardAppearSeconds = 0.5f;

        /// <summary>本編の終わり方です。</summary>
        public enum EndKind
        {
            /// <summary>まだ終わっていないか、スタッフが飛ばしました。</summary>
            Skipped,

            /// <summary>制限時間が過ぎました。</summary>
            TimeUp,

            /// <summary>すべての欲しい物が届きました。</summary>
            AllAnswered,

            /// <summary>まだ届いていない人はいますが、全員倒れていて、出せる欲しい物がありません。</summary>
            NobodyLeft,
        }

        /// <summary>直前の本編の終わり方です。エンディングが読みます。</summary>
        public static EndKind End { get; private set; }

        /// <summary>直前の本編で、欲しがられていた物を届けた数です。エンディングが読みます。</summary>
        public static int Answered { get; private set; }

        /// <summary>直前の本編の点数です。続けて届けるほど、1 回の点が増えます。エンディングが読みます。</summary>
        public static int Score { get; private set; }

        protected override async Awaitable Run()
        {
            if (scoreBoard == null) scoreBoard = FindFirstObjectByType<ScoreBoard>();
            if (scoreBoard == null) Debug.LogWarning("[MainGame] ScoreBoard が見つかりません。残り時間と点数は出ません。", this);

            Answered = 0;
            Score = 0;
            End = EndKind.Skipped;
            int streak = 0;

            // 合図の間に届いた物も数えるため、合図より先に覚え始めます。
            using var watch = new FoodWatch();
            await PlayOpening();

            float end = Time.time + seconds;
            while (Time.time < end)
            {
                if (NothingLeftToAnswer(out bool allAnswered))
                {
                    await Wait.Seconds(Mathf.Min(lastWishSeconds, end - Time.time));
                    End = allAnswered ? EndKind.AllAnswered : EndKind.NobodyLeft;
                    return;
                }
                if (scoreBoard != null) scoreBoard.ShowRemainingSeconds(Mathf.CeilToInt(Mathf.Min(end - Time.time, seconds)), Mathf.RoundToInt(seconds));

                // 残り時間の表示を更新するため、待つのは長くても 1 秒にします。
                // 0 を渡すと無制限に待つので、短くても 0.01 秒にします。
                if (!await Wait.Until(() => watch.HasDelivery, Mathf.Clamp(end - Time.time, 0.01f, 1f))) continue;
                Delivery? got = watch.TakeDelivery();
                if (!got.Value.WasWanted)
                {
                    // 頼まれていない物を届けると、続けた数が途切れます。
                    streak = 0;
                    if (scoreBoard != null) scoreBoard.ShowScore(Score, streak, gainedPoints: 0);
                    // 近くの村人が倒れて、その人の欲しい物が消えます。空いた分を、ほかの村人の欲しい物で埋めます。
                    Field.Get(got.Value.Field).WantAll();
                    continue;
                }

                Answered++;
                SayBack(got.Value.Food);
                streak++;
                int gained = PointsPerWish * Mathf.Min(streak, MaxStreakMultiplier);
                Score += gained;
                if (scoreBoard != null) scoreBoard.ShowScore(Score, streak, gained);
                Field.Get(got.Value.Field).WantAll(); // 届けたフィールドに、次の欲しい物を出します。
            }
            End = EndKind.TimeUp;
        }

        // 霞が晴れてすぐ時計を動かすと、体験者は心の準備ができません。景色、言葉、点数の板、欲しい物の順に、1 つずつ見せます。
        async Awaitable PlayOpening()
        {
            MainOpeningSettings opening = MainOpeningSettings.Load();
            if (!opening.PlaysOpening)
            {
                ShowBoard();
                foreach (Field field in Field.All) field.WantAll();
                if (scoreBoard != null) scoreBoard.ShowStartBanner();
                return;
            }

            var sounds = new OpeningSounds();
            // まだ何も頼まれていないので、この間に届いた物で村人を倒しません。
            WrongFoodReactions.ForChapter = WrongFoodReaction.None;
            try
            {
                await Wait.Seconds(opening.LookSeconds);
                await Miko.Say(opening.Line, opening.Voice);
                ShowBoard();
                await Wait.Seconds(BoardAppearSeconds);

                var fields = new List<Field>(Field.All);
                for (int i = 0; i < fields.Count; i++)
                {
                    sounds.PlayClap(opening.Volume);
                    fields[i].WantAll();
                    await Wait.Seconds(opening.BeatSeconds(i, fields.Count));
                }
                sounds.PlayDrum(opening.Volume);
                if (scoreBoard != null) scoreBoard.ShowStartBanner();
            }
            finally
            {
                WrongFoodReactions.ForChapter = null;
                sounds.DestroyClipsAfterPlaying();
            }
        }

        void ShowBoard()
        {
            if (scoreBoard == null) return;
            scoreBoard.ShowScore(Score, streak: 0, gainedPoints: 0);
            scoreBoard.ShowRemainingSeconds(Mathf.RoundToInt(seconds), Mathf.RoundToInt(seconds));
        }

        // 続けて届いたら、新しいほうの文に切り替わります。
        static void SayBack(GameObject food)
        {
            if (food == null || !food.TryGetComponent(out FoodItem item) || string.IsNullOrEmpty(item.BackLine)) return;
            Miko.SayNow(item.BackLine, item.BackVoice);
        }

        // 出ている欲しい物も、これから出せる欲しい物も無いかを調べます。フィールドが 1 つも無いシーンでは、すぐ終わらないよう false を返します。
        static bool NothingLeftToAnswer(out bool allAnswered)
        {
            bool hasField = false;
            allAnswered = true;
            foreach (Field field in Field.All)
            {
                hasField = true;
                if (field.IsOpen || field.CanOpen) return false;
                allAnswered &= field.IsAllAnswered;
            }
            return hasField;
        }

        protected internal override void OnRestart()
        {
            if (scoreBoard != null) scoreBoard.HideAndClear();
        }
    }
}
