using System;
using MouthOfGod.Food;
using UnityEngine;
using UnityEngine.Serialization;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// チュートリアルの場面の土台です。出す食感・影の濃さ・催促・名前の伝え方を、1 か所にまとめます。
    /// </summary>
    /// <remarks>
    /// <para>
    /// 1 つの待ちにつき、催促は 2 回までです。1 回目と 2 回目は、違う文にします。
    /// 同じ文を何度も言うと、体験者がうるさく感じるためです。
    /// </para>
    /// <para>もう済んでいる操作は、頼みません。</para>
    /// <para>
    /// 食感は、順番や秒数ではなく、感じて見分けてもらいます。
    /// そのため、巫女は先に答え方を説明しません。食べ物が生まれたあとに、その食感の名前を言います。
    /// </para>
    /// </remarks>
    public abstract class TutorialChapter : Chapter
    {
        [Header("食感と影")]
        [Tooltip("この段で出す食感の ID です。少ない数から始めて、段ごとに増やします。")]
        [SerializeField] string[] textures = { "placeholder-e" };
        [Tooltip("食感が入れ替わる間隔（秒）です。動く時間（実機で最大 1 秒）を引いた残りが、味わう時間です。4 秒なら 3 秒以上残り、本編（1.5 秒ごとに 20 % 動き、残りは 1.3 秒）の 2 倍を超えます。3 秒で感じ分けられるかは、実機で未確認です。")]
        [SerializeField, Min(0.1f)] float textureSeconds = 4f;
        [Tooltip("影の濃さ（0〜1）です。0 なら出しません。値の根拠は docs/tutorial-lines.md の「調整できる値」にあります。")]
        [SerializeField, Range(0f, 1f)] float shadowOpacity = 0.75f;
        [Tooltip("影を出す部品です。空なら影を出しません。")]
        [SerializeField] FoodShadow shadow;

        [Header("催促（仮の値）")]
        [Tooltip("体験者が動かないとき、1 回目の催促までの秒数です。")]
        [SerializeField, Min(0.1f)] float firstHintSeconds = 10f;
        [Tooltip("1 回目の催促から、2 回目の催促までの秒数です。")]
        [SerializeField, Min(0.1f)] float secondHintSeconds = 15f;

        [Tooltip("決定してから、フォークを口から抜くよう言うまでの秒数です。一の段は 0 にして、すぐに言います。ほかの段は、抜かずに待っている人にだけ言います。FoodLaunchSettings の Max Hold Seconds より短くします。")]
        [SerializeField, Min(0f)] float pullOutHintSeconds = 1.2f;

        [Header("正解したとき・間違えたとき")]
        [Tooltip("頼んだ食べ物が生まれて飛び立つときに、一度だけ出す演出です。終わると自分で消える物にします。空なら出しません。")]
        [SerializeField] GameObject rightFoodEffect;

        [Tooltip("頼んだ物と違う食べ物が生まれて飛び立つときに、一度だけ出す演出です。終わると自分で消える物にします。空なら出しません。")]
        [SerializeField] GameObject wrongFoodEffect;

        [Tooltip("間違いの演出だけを、さらに大きくする倍率です。1 で、正解の演出と同じ扱いになります。1.3 を超えると、墨のしみが台の手前の縁からはみ出します。")]
        [SerializeField, Min(0.1f)] float wrongFoodEffectScale = 1.25f;

        [Tooltip("上の 2 つの演出を出す所です。大きさも、この物の Scale に合わせます。空なら出しません。")]
        [SerializeField, FormerlySerializedAs("rightFoodPlace")] Transform foodEffectPlace;

        [Header("どの段でも使う声（空なら字幕だけ）")]
        [SerializeField] AudioClip nearCloudVoice;
        [SerializeField] AudioClip hintPierceVoice;
        [SerializeField] AudioClip tasteVoice;
        [SerializeField] AudioClip hintMouthVoice;
        [SerializeField] AudioClip pressVoice;
        [SerializeField] AudioClip goOnVoice;
        [SerializeField] AudioClip pullOutVoice;
        [SerializeField] AudioClip tasteSlowlyVoice;
        [SerializeField] AudioClip feelsRightVoice;
        [SerializeField] AudioClip footprintsVoice;
        [SerializeField] AudioClip glowingPlaceVoice;
        [SerializeField] AudioClip moveOnVoice;
        [Tooltip("食べ物が生まれたあとに、名前を言う声です。食べ物ごとに 1 つ入れます。")]
        [SerializeField] FoodVoice[] nameVoices = new FoodVoice[0];

        /// <summary>食べ物 1 つと、その名前を言う声です。</summary>
        [Serializable]
        struct FoodVoice
        {
            [Tooltip("食べ物の Prefab です。")]
            public GameObject food;

            [Tooltip("この食べ物の名前を言う声です。")]
            public AudioClip voice;
        }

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

        /// <summary>選ぶ食感がある段で、決定しない人への催促です。</summary>
        protected Hint[] ChooseHints => new[]
        {
            new Hint("Taste it slowly. Trust your mouth.", tasteSlowlyVoice),
            new Hint("When it feels right, press the button.", feelsRightVoice),
        };

        /// <summary>ボタンを押すよう伝えるセリフです。</summary>
        protected Hint PressHint => new Hint("Press the button. The cloud will become a blessing.", pressVoice);

        /// <summary>食感が 1 つの段で、決定しない人への 2 回目の催促です。</summary>
        protected Hint GoOnHint => new Hint("Go on, press the button.", goOnVoice);

        /// <summary>足あとの所へ行かない人への催促です。</summary>
        protected Hint FootprintsHint => new Hint("Follow the footprints.", footprintsVoice);

        /// <summary>光っている所へ行かない人への催促です。</summary>
        protected Hint GlowingPlaceHint => new Hint("Go to the place that glows.", glowingPlaceVoice);

        /// <summary>この段の食感に絞り、影を出せるようにします。場面の始めに呼びます。</summary>
        protected void StartFeeling()
        {
            Textures.Use(textures, textureSeconds);
            if (shadow != null) shadow.Show(shadowOpacity);
        }

        /// <inheritdoc/>
        /// <remarks>食感・影・雲を、元に戻します。</remarks>
        protected override void CleanUp()
        {
            Textures.UseAll();
            if (shadow != null) shadow.Hide();
            Clouds.Calm();
        }

        /// <summary>頼んだ食べ物を、食感で選んでもらいます。生まれるたびに、その食感の名前を言います。</summary>
        /// <param name="watch">食べ物の記録です。</param>
        /// <param name="wanted">頼んだ食べ物の Prefab です。</param>
        /// <param name="back">頼んだ物が生まれたときに喜ぶセリフです。名前より先に言います。</param>
        /// <param name="findVoice">違う物が生まれたあとに、もう一度頼む声です。</param>
        /// <param name="tasting">初めて雲を口に入れたときに呼びます。<see langword="null"/> なら呼びません。</param>
        /// <returns>頼んだ物が生まれたら <see langword="true"/> です。試す回数を使い切るか、時間切れなら <see langword="false"/> です。</returns>
        /// <remarks>
        /// 試せる回数は、この段の食感の数と同じです。
        /// 全部の食感を 1 回ずつ間違えても足りる回数で、正解を出すまで止めないためです。
        /// </remarks>
        protected async Awaitable<bool> LetChoose(FoodWatch watch, GameObject wanted, Hint back, AudioClip findVoice, Action tasting = null)
        {
            for (int tried = 0; tried < textures.Length; tried++)
            {
                if (tried > 0) Miko.SayNow($"Now, find the {wanted.name}.", findVoice);
                GameObject food = await WaitForFood(watch, ChooseHints, SayPierce, tried == 0 ? tasting : null);
                if (food == null) return false;
                _ = (food == wanted
                    ? ShowWhenItTakesOff(watch.TakenFlight, rightFoodEffect, scale: 1f)
                    : ShowWhenItTakesOff(watch.TakenFlight, wrongFoodEffect, wrongFoodEffectScale));
                if (food == wanted) await Miko.Say(back.Text, back.Voice);
                await SayName(NameLine(food), food);
                if (food == wanted) return true;
            }
            return false;
        }

        // 食べ物が口の前から飛び立つときに、正解か間違いの演出を出します。
        // 落ちた所には出しません。台を越えて奥の床に落ちると、台に隠れて見えないためです。
        async Awaitable ShowWhenItTakesOff(FoodFlight flight, GameObject effect, float scale)
        {
            if (flight == null || effect == null || foodEffectPlace == null) return;
            bool hasTakenOff = false;
            void Flight_Released(FoodFlight released) => hasTakenOff = true;
            flight.Released += Flight_Released;
            // 場面が替わると食べ物は消えるので、そのときは出さずに終わります。
            while (flight != null && !hasTakenOff) await Awaitable.NextFrameAsync(destroyCancellationToken);
            if (flight == null) return;
            flight.Released -= Flight_Released;
            Instantiate(effect, foodEffectPlace.position, Quaternion.identity).transform.localScale = foodEffectPlace.lossyScale * scale;
        }

        /// <summary>食感と食べ物の対応を伝えるセリフです。</summary>
        /// <param name="food">生まれた食べ物の Prefab です。</param>
        protected static string NameLine(GameObject food) => $"That is how the {food.name} feels.";

        /// <summary>生まれた食べ物の名前を言い、言い終わるまで待ちます。</summary>
        /// <param name="text">字幕に出すセリフです。</param>
        /// <param name="food">生まれた食べ物の Prefab です。声を選ぶのに使います。</param>
        protected Awaitable SayName(string text, GameObject food)
            => Miko.Say(text, Array.Find(nameVoices, v => v.food == food).voice);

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
        /// <param name="nothingBorn">決定しても何も生まれなかったときに呼びます。どの場所の前にもいないときです。</param>
        /// <param name="tasting">雲を口に入れるたびに呼びます。<see langword="null"/> なら呼びません。</param>
        /// <param name="stop">食べ物を待たずに終える条件です。<see langword="null"/> なら使いません。</param>
        /// <returns>生まれた食べ物の元の Prefab です。時間切れか、<paramref name="stop"/> で終えたときは <see langword="null"/> です。</returns>
        protected async Awaitable<GameObject> WaitForFood(FoodWatch watch, Hint[] decideHints, Action nothingBorn, Action tasting = null, Func<bool> stop = null)
        {
            bool IsOver() => watch.HasFood || (stop != null && stop());
            while (!IsOver())
            {
                // 説明の途中で決定していたら、雲を刺すよう言わずに、抜くのを待ちます。
                if (Foods.IsHeld)
                {
                    await WaitToPullOut(IsOver);
                    continue;
                }
                if (!await WaitWithHints(() => IsOver() || Player.HasCloudOnFork, PierceHints)) return null;
                if (!await WaitWithHints(() => IsOver() || Player.HasForkInMouth, MouthHints)) return null;
                if (IsOver()) break;
                tasting?.Invoke();
                if (!await WaitWithHints(() => IsOver() || !Player.HasCloudOnFork, decideHints)) return null;
                await WaitToPullOut(IsOver);
                if (!IsOver()) nothingBorn();
            }
            return watch.TakeFood();
        }

        // 決定したあと、フォークを口から抜いて食べ物が飛び出すまで待ちます。抜かない人には、抜くよう言います。
        // 抜かなくても、FoodSpawner が Max Hold Seconds で飛び出させるので、必ず終わります。
        async Awaitable WaitToPullOut(Func<bool> isOver)
        {
            bool IsDone() => isOver() || !Foods.IsHeld;
            if (pullOutHintSeconds > 0f && await Wait.Until(IsDone, pullOutHintSeconds)) return;
            if (!IsDone()) Miko.SayNow("Now, pull it out!", pullOutVoice);
            await Wait.Until(IsDone);
        }

        /// <summary>セリフを言い終わるまで待ちます。その間に決定するか、食べ物が生まれたら、待つのをやめます。</summary>
        /// <param name="watch">食べ物の記録です。</param>
        /// <param name="text">字幕に出すセリフです。</param>
        /// <param name="voice">声です。<see langword="null"/> なら字幕だけです。</param>
        protected static async Awaitable SayUntilFoodIsBorn(FoodWatch watch, string text, AudioClip voice)
        {
            if (!Miko.SayNow(text, voice)) return;
            await Wait.Frame();
            await Wait.Until(() => watch.HasFood || Foods.IsHeld || !Miko.IsSpeaking);
        }

        /// <summary>雲を刺すよう伝えます。</summary>
        protected void SayPierce() => Miko.SayNow("Pierce a cloud with your fork.", hintPierceVoice);

        /// <summary>光っている所へ行くよう伝えます。</summary>
        protected void SayGoToGlowingPlace() => Miko.SayNow(GlowingPlaceHint.Text, GlowingPlaceHint.Voice);

        /// <summary>できないまま時間切れになった人に、先へ進むことを伝えます。</summary>
        /// <remarks>できていないのに、ほめないために使います。</remarks>
        protected Awaitable SayMoveOn() => Miko.Say("Do not worry, our god. Let us go on.", moveOnVoice);
    }
}
