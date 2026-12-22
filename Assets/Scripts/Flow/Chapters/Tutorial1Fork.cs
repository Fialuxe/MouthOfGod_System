using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>チュートリアル 1「フォークの使い方」（シナリオブック S3）です。</summary>
    /// <remarks>
    /// 雲を刺し、口に入れ、食感を感じて、ボタンで決めてもらいます。
    /// 途中で食べ物が生まれたら、残りの説明を飛ばして喜びます。
    /// </remarks>
    public sealed class Tutorial1Fork : TutorialChapter
    {
        const int TextureChangesToFeel = 3;

        [Header("声（空なら字幕だけ）")]
        [SerializeField] AudioClip takeForkVoice;
        [SerializeField] AudioClip mouthVoice;
        [SerializeField] AudioClip feelVoice;
        [SerializeField] AudioClip buttonVoice;
        [SerializeField] AudioClip firstBlessingVoice;

        protected override async Awaitable Run()
        {
            using var watch = new FoodWatch();
            bool isBorn = await TeachFork(watch);
            Clouds.Calm();
            if (!isBorn)
            {
                await SayMoveOn();
                return;
            }
            await Miko.Say("Look! A blessing, born from your mouth!", firstBlessingVoice);
            await Wait.Seconds(1f);
        }

        // 食べ物が生まれたら true、時間切れなら false を返します。
        async Awaitable<bool> TeachFork(FoodWatch watch)
        {
            // 1. 雲を刺してもらいます。
            Clouds.Glow();
            if (!Player.HasCloudOnFork) Miko.SayNow("Take your fork, and pierce the glowing cloud.", takeForkVoice);
            if (!await WaitWithHints(() => watch.HasFood || Player.HasCloudOnFork, PierceHints)) return false;
            await Wait.Seconds(0.5f);

            // 2. 口に入れてもらいます。
            if (!watch.HasFood && !Player.HasForkInMouth) Miko.SayNow("Now bring it to your mouth.", mouthVoice);
            if (!await WaitWithHints(() => watch.HasFood || Player.HasForkInMouth, MouthHints)) return false;

            // 3. 食感が切り替わるのを感じてもらいます。口から出した人には、もう一度入れてもらいます。
            if (!watch.HasFood) Miko.SayNow("Can you feel it? The feel keeps changing.", feelVoice);
            string lastTexture = Player.Texture;
            int changes = 0;
            bool HasFeltChanges()
            {
                if (Player.Texture != lastTexture) changes++;
                lastTexture = Player.Texture;
                return changes >= TextureChangesToFeel;
            }
            if (!await WaitWithHints(() => watch.HasFood || HasFeltChanges(), MouthHints)) return false;

            // 4. ボタンで決めてもらいます。
            if (!watch.HasFood) Miko.SayNow("When it feels right, press the button.", buttonVoice);
            return await WaitForFood(watch, ButtonHints) != null;
        }

        protected override void CleanUp() => Clouds.Calm();
    }
}
