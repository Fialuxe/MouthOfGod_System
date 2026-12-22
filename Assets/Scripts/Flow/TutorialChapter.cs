using System;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// チュートリアルの場面の土台です。雲を刺してから食べ物が生まれるまでの、催促のしかたを 1 か所にまとめます。
    /// </summary>
    /// <remarks>
    /// <para>
    /// 1 つの待ちにつき、催促は 2 回までです。1 回目と 2 回目は、違う文にします。
    /// 同じ文を何度も言うと、体験者がうるさく感じるためです。
    /// </para>
    /// <para>もう済んでいる操作は、頼みません。</para>
    /// </remarks>
    public abstract class TutorialChapter : Chapter
    {
        /// <summary>りんごを自分で生めたときに、<see cref="Chapter.Memory"/> に入れる印です。</summary>
        /// <remarks>これがある人にだけ、「りんごの食感」と言えます。</remarks>
        protected const string AppleCreated = "apple-created";

        [Header("催促（仮の値）")]
        [Tooltip("体験者が動かないとき、1 回目の催促までの秒数です。")]
        [SerializeField, Min(0.1f)] float firstHintSeconds = 10f;
        [Tooltip("1 回目の催促から、2 回目の催促までの秒数です。")]
        [SerializeField, Min(0.1f)] float secondHintSeconds = 15f;

        [Header("どの段でも使う声（空なら字幕だけ）")]
        [SerializeField] AudioClip nearCloudVoice;
        [SerializeField] AudioClip hintPierceVoice;
        [SerializeField] AudioClip tasteVoice;
        [SerializeField] AudioClip hintMouthVoice;
        [SerializeField] AudioClip pressVoice;
        [SerializeField] AudioClip feelsRightVoice;
        [SerializeField] AudioClip glowingPlaceVoice;
        [SerializeField] AudioClip moveOnVoice;

        /// <summary>巫女の催促 1 つです。</summary>
        protected readonly struct Hint
        {
            /// <param name="text">字幕に出すセリフです。</param>
            /// <param name="voice">声です。<see langword="null"/> なら字幕だけです。</param>
            /// <param name="shown">催促と同時にすることです。<see langword="null"/> なら何もしません。</param>
            public Hint(string text, AudioClip voice, Action shown = null)
            {
                Text = text;
                Voice = voice;
                Shown = shown;
            }

            public string Text { get; }
            public AudioClip Voice { get; }
            public Action Shown { get; }
        }

        /// <summary>刺さない人への催促です。</summary>
        protected Hint[] PierceHints => new[]
        {
            new Hint("It floats before you. Pierce the glowing cloud.", nearCloudVoice, Clouds.Approach),
            new Hint("Pierce a cloud with your fork.", hintPierceVoice),
        };

        /// <summary>口に入れない人への催促です。</summary>
        protected Hint[] MouthHints => new[]
        {
            new Hint("Taste the cloud. Put it in your mouth.", tasteVoice),
            new Hint("Bring it to your mouth.", hintMouthVoice),
        };

        /// <summary>決定しない人への催促です。</summary>
        protected Hint[] ButtonHints => new[]
        {
            new Hint("Press the button. The cloud will become a blessing.", pressVoice),
            new Hint("When it feels right, press the button.", feelsRightVoice),
        };

        /// <summary>光っている所へ行かない人への催促です。</summary>
        protected Hint GlowingPlaceHint => new Hint("Go to the place that glows.", glowingPlaceVoice);

        /// <summary>条件が満たされるまで待ちます。動きがなければ、<paramref name="hints"/> を順に言います。</summary>
        /// <param name="done">待つ条件です。</param>
        /// <param name="hints">催促です。言い終えたら、あとは黙って待ちます。</param>
        /// <returns>条件が満たされたら <see langword="true"/>、場面の時間切れなら <see langword="false"/> です。</returns>
        protected async Awaitable<bool> WaitWithHints(Func<bool> done, params Hint[] hints)
        {
            float hintSeconds = firstHintSeconds;
            foreach (Hint hint in hints)
            {
                // Remaining の 0 は「無制限」の意味なので、短い方を選ぶときは別に扱います。
                bool isLimited = Remaining > 0f;
                if (await Wait.Until(done, isLimited ? Mathf.Min(hintSeconds, Remaining) : hintSeconds)) return true;
                if (GaveUp) return false;
                hint.Shown?.Invoke();
                Miko.SayNow(hint.Text, hint.Voice);
                hintSeconds = secondHintSeconds;
            }
            return await Wait.Until(done, Remaining);
        }

        /// <summary>雲を刺し、口に入れ、決定して、食べ物が生まれるまで待ちます。</summary>
        /// <param name="watch">食べ物の記録です。呼ぶ前に生まれていた物も受け取ります。</param>
        /// <param name="decideHints">口に入れてから決定しない人への催促です。</param>
        /// <param name="tasting">雲を口に入れるたびに呼びます。<see langword="null"/> なら呼びません。</param>
        /// <param name="stop">食べ物を待たずに終える条件です。<see langword="null"/> なら使いません。</param>
        /// <returns>生まれた食べ物の元の Prefab です。時間切れか、<paramref name="stop"/> で終えたときは <see langword="null"/> です。</returns>
        /// <remarks>
        /// どのフィールドの前にもいないと、決定しても何も生まれません。
        /// そのときは、光る所へ行くよう伝えて、もう一度待ちます。
        /// </remarks>
        protected async Awaitable<GameObject> WaitForFood(FoodWatch watch, Hint[] decideHints, Action tasting = null, Func<bool> stop = null)
        {
            bool IsOver() => watch.HasFood || (stop != null && stop());
            while (!IsOver())
            {
                if (!await WaitWithHints(() => IsOver() || Player.HasCloudOnFork, PierceHints)) return null;
                if (!await WaitWithHints(() => IsOver() || Player.HasForkInMouth, MouthHints)) return null;
                if (IsOver()) break;
                tasting?.Invoke();
                if (!await WaitWithHints(() => IsOver() || !Player.HasCloudOnFork, decideHints)) return null;
                if (!IsOver()) SayGoToGlowingPlace();
            }
            return watch.TakeFood();
        }

        /// <summary>セリフを言い終わるまで待ちます。その間に食べ物が生まれたら、待つのをやめます。</summary>
        /// <param name="watch">食べ物の記録です。</param>
        /// <param name="text">字幕に出すセリフです。</param>
        /// <param name="voice">声です。<see langword="null"/> なら字幕だけです。</param>
        protected static async Awaitable SayUntilFoodIsBorn(FoodWatch watch, string text, AudioClip voice)
        {
            if (!Miko.SayNow(text, voice)) return;
            await Wait.Frame();
            await Wait.Until(() => watch.HasFood || !Miko.IsSpeaking);
        }

        /// <summary>光っている所へ行くよう伝えます。</summary>
        protected void SayGoToGlowingPlace() => Miko.SayNow(GlowingPlaceHint.Text, GlowingPlaceHint.Voice);

        /// <summary>できないまま時間切れになった人に、先へ進むことを伝えます。</summary>
        /// <remarks>できていないのに、ほめないために使います。</remarks>
        protected Awaitable SayMoveOn() => Miko.Say("Do not worry, our god. Let us go on.", moveOnVoice);
    }
}
