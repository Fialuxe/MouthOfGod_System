using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>チュートリアル 2「物が生まれる」（シナリオブック S4）です。お供え物のりんごを、口から生んでもらいます。</summary>
    /// <remarks>自分で生めたら、<see cref="Chapter.Memory"/> に <see cref="TutorialChapter.AppleCreated"/> を入れます。</remarks>
    public sealed class Tutorial2Spawn : TutorialChapter
    {
        [Tooltip("村人が供えたお供え物です。この場面の間だけ出します。空なら何も出しません。")]
        [SerializeField] GameObject offering;

        [Tooltip("生んでほしい食べ物です。食べ物の Prefab を入れます。")]
        [SerializeField] GameObject wantedFood;

        [Tooltip("この場面の間、どこに立っていても Wanted Food を生む食感の ID です。本編の山と同じにします。順番の最後に並べます。placeholder- で始まる値は仮の ID です。")]
        [SerializeField] string[] wantedTextures = { "placeholder-e", "placeholder-f" };

        [Header("声（空なら字幕だけ）")]
        [SerializeField] AudioClip createAppleVoice;
        [SerializeField] AudioClip patientVoice;
        [SerializeField] AudioClip eachFeelVoice;
        [SerializeField] AudioClip fifthFeelVoice;
        [SerializeField] AudioClip wrongVoice;
        [SerializeField] AudioClip notYetVoice;
        [SerializeField] AudioClip rememberFeelVoice;

        protected override async Awaitable Run()
        {
            using var watch = new FoodWatch();
            if (offering != null) offering.SetActive(true);
            foreach (string texture in wantedTextures) Foods.Override(texture, wantedFood);
            Clouds.Glow();
            Miko.SayNow("Now, create the apple the villagers once offered you.", createAppleVoice);

            bool isBorn = await WaitForWantedFood(watch);
            if (offering != null) offering.SetActive(false);
            if (!isBorn)
            {
                await SayMoveOn();
                return;
            }
            Memory.Add(AppleCreated);
            await Miko.Say("The apple! Remember this feel.", rememberFeelVoice);
            await Wait.Seconds(1f);
        }

        // りんごが生まれたら true、時間切れなら false を返します。
        async Awaitable<bool> WaitForWantedFood(FoodWatch watch)
        {
            // 食感は必ず 1 番目から始まるので、順番が確かな手がかりになります。
            var waitHints = new[]
            {
                new Hint("Each feel brings a different blessing. Wait for the apple.", eachFeelVoice),
                new Hint("The fifth feel is the apple.", fifthFeelVoice),
            };
            int mistakes = 0;
            while (!GaveUp)
            {
                bool isFirstTry = mistakes == 0;
                GameObject food = await WaitForFood(watch, waitHints, () =>
                {
                    if (isFirstTry) Miko.SayNow("Be patient. The apple comes late.", patientVoice);
                });
                if (food == null) return false;
                if (food == wantedFood) return true;

                mistakes++;
                if (mistakes == 1) Miko.SayNow("That too is a blessing — but now, the apple.", wrongVoice);
                else if (mistakes == 2) Miko.SayNow("Not yet. Wait a little longer.", notYetVoice);
                else Miko.SayNow("The fifth feel is the apple.", fifthFeelVoice);
            }
            return false;
        }

        protected override void CleanUp()
        {
            if (offering != null) offering.SetActive(false);
            Foods.ClearOverrides();
            Clouds.Calm();
        }
    }
}
