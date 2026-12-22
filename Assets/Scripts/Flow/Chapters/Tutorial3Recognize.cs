using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>チュートリアル 3「影に頼らず感じ分ける」（シナリオブック S5）です。頼まれた物を、食感で選んで生んでもらいます。</summary>
    /// <remarks>食感は 3 つで、影は薄くします。</remarks>
    public sealed class Tutorial3Recognize : TutorialChapter
    {
        [Tooltip("生んでほしい食べ物です。食べ物の Prefab を入れます。前の段と違う物にします。同じ物だと、前と同じ食感で決定するだけで済むためです。")]
        [SerializeField] GameObject wantedFood;

        [Header("声（空なら字幕だけ）")]
        [SerializeField] AudioClip askVoice;
        [SerializeField] AudioClip backVoice;
        [SerializeField] AudioClip findVoice;

        protected override async Awaitable Run()
        {
            using var watch = new FoodWatch();
            StartFeeling();
            Clouds.Glow();
            Miko.SayNow($"Now, the {wantedFood.name}. Trust your mouth.", askVoice);
            var back = new Hint($"The {wantedFood.name} is back, too!", backVoice);
            if (!await LetChoose(watch, wantedFood, back, findVoice)) await SayMoveOn();
        }
    }
}
