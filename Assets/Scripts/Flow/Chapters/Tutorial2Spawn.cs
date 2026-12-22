using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>チュートリアル 2「食感と物を結び付ける」（シナリオブック S4）です。お供え物のりんごを、口から生んでもらいます。</summary>
    /// <remarks>対比の大きい 2 つの食感を、影を見ながら感じ分けてもらいます。</remarks>
    public sealed class Tutorial2Spawn : TutorialChapter
    {
        [Tooltip("村人が供えたお供え物です。この場面の間だけ出します。空なら何も出しません。")]
        [SerializeField] GameObject offering;

        [Tooltip("生んでほしい食べ物です。食べ物の Prefab を入れます。")]
        [SerializeField] GameObject wantedFood;

        [Header("声（空なら字幕だけ）")]
        [SerializeField] AudioClip createAppleVoice;
        [SerializeField] AudioClip whenYouFeelVoice;
        [SerializeField] AudioClip backVoice;
        [SerializeField] AudioClip findVoice;

        protected override async Awaitable Run()
        {
            using var watch = new FoodWatch();
            StartFeeling();
            if (offering != null) offering.SetActive(true);
            Clouds.Glow();
            Miko.SayNow($"Now, create the {wantedFood.name} again.", createAppleVoice);

            bool isBorn = await LetChoose(watch, wantedFood, new Hint($"The {wantedFood.name} is back!", backVoice), findVoice,
                () => Miko.SayNow($"When you feel the {wantedFood.name}, press the button.", whenYouFeelVoice));
            if (offering != null) offering.SetActive(false);
            if (!isBorn) await SayMoveOn();
        }

        protected override void CleanUp()
        {
            base.CleanUp();
            if (offering != null) offering.SetActive(false);
        }
    }
}
