using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>チュートリアル 1「フォークの使い方」（シナリオブック S3）です。</summary>
    /// <remarks>
    /// 食感は 1 つだけです。選ばせずに、雲を刺し、口に入れ、ボタンを押し、口から抜く順番を覚えてもらいます。
    /// 途中で食べ物が生まれたら、残りの説明を飛ばして喜びます。
    /// </remarks>
    public sealed class Tutorial1Fork : TutorialChapter
    {
        [Header("声（空なら字幕だけ）")]
        [SerializeField] AudioClip takeForkVoice;
        [SerializeField] AudioClip mouthVoice;
        [SerializeField] AudioClip feelVoice;
        [SerializeField] AudioClip firstBlessingVoice;

        protected override async Awaitable Run()
        {
            using var watch = new FoodWatch();
            StartFeeling();
            GameObject food = await TeachFork(watch);
            Clouds.Calm();
            if (food == null)
            {
                await SayMoveOn();
                return;
            }
            await Miko.Say("Look! A blessing, born from your mouth!", firstBlessingVoice);
            await SayName(NameLine(food), food);
        }

        // 生まれた食べ物の Prefab を返します。時間切れなら null です。
        async Awaitable<GameObject> TeachFork(FoodWatch watch)
        {
            // 1. 雲を刺してもらいます。
            Clouds.Glow();
            if (!Player.HasCloudOnFork) Miko.SayNow("Take your fork, and pierce the glowing cloud.", takeForkVoice);
            if (!await WaitWithHints(() => watch.HasFood || Player.HasCloudOnFork, PierceHints)) return null;
            await Wait.Seconds(0.5f);

            // 2. 口に入れてもらいます。
            if (!watch.HasFood && !Player.HasForkInMouth) Miko.SayNow("Now bring it to your mouth.", mouthVoice);
            if (!await WaitWithHints(() => watch.HasFood || Player.HasForkInMouth, MouthHints)) return null;

            // 3. 食感に気づいてもらってから、ボタンを押してもらいます。
            if (!watch.HasFood) await SayUntilFoodIsBorn(watch, "Can you feel it?", feelVoice);
            if (!watch.HasFood && Player.HasCloudOnFork) Miko.SayNow(PressHint.Text, PressHint.Voice);
            return await WaitForFood(watch, new[] { GoOnHint }, SayPierce);
        }
    }
}
