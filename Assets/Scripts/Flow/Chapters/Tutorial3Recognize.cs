using MouthOfGod.Village;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// チュートリアル 3「場所で変わる・欲しい物」（シナリオブック S5）です。
    /// りんごと同じ食感を今いる所で試してもらい、場所ごとに恵みが違うことを見せます。
    /// </summary>
    /// <remarks>生まれる食べ物は、本編と同じ規則で決まります。ここでは決め直しません。</remarks>
    public sealed class Tutorial3Recognize : TutorialChapter
    {
        [Tooltip("食べ物を欲しがるフィールドの ID です（village / mountain / sea / grassland）。")]
        [SerializeField] string field = "sea";
        [Tooltip("届けてほしい食べ物です。食べ物の Prefab を入れます。")]
        [SerializeField] GameObject wantedFood;

        [Header("声（空なら字幕だけ）")]
        [SerializeField] AudioClip troubledVoice;
        [SerializeField] AudioClip sameFeelVoice;
        [SerializeField] AudioClip tryPlaceVoice;
        [SerializeField] AudioClip differentBlessingVoice;
        [SerializeField] AudioClip fishBySeaVoice;
        [SerializeField] AudioClip splendidVoice;

        /// <summary>この場面で魚がたまたま海に届いたときに、<see cref="Chapter.Memory"/> に入れる印です。</summary>
        /// <remarks>チュートリアル 4 は、これがあると歩く所を飛ばします。</remarks>
        internal const string DeliveredEarly = "fish-delivered-early";

        protected override async Awaitable Run()
        {
            // 頼まれて試しただけの人の前で、村人を倒さないためです。
            WrongFoodReactions.ForChapter = WrongFoodReaction.None;

            // 1. 海の人に、魚を欲しがらせます。
            using var watch = new FoodWatch();
            Field target = Field.Get(field);
            target.Want(wantedFood);
            target.Glow(true);
            Clouds.Glow();
            await SayUntilFoodIsBorn(watch, "Oh, the people by the sea are troubled. They want fish.", troubledVoice);

            // 2. 今いる所で、何か 1 つ生んでもらいます。
            if (!watch.HasFood)
            {
                if (Memory.Contains(AppleCreated)) Miko.SayNow("Try the feel of the apple again.", sameFeelVoice);
                else Miko.SayNow("Pierce a cloud, and see what this place gives.", tryPlaceVoice);
            }
            GameObject food = await WaitForFood(watch, ButtonHints);
            if (food == null)
            {
                await SayMoveOn();
                return;
            }

            // 3. 目の前の結果に、場所の規則を 1 つだけ添えます。
            if (food != wantedFood)
            {
                await Miko.Say("A different blessing! Each place has its own.", differentBlessingVoice);
                return;
            }
            await Miko.Say("A fish! By the sea, that feel brings fish.", fishBySeaVoice);
            if (!watch.HasDelivered(field, wantedFood)) return;
            Memory.Add(DeliveredEarly);
            await Miko.Say("Splendid!", splendidVoice);
        }

        protected override void CleanUp()
        {
            WrongFoodReactions.ForChapter = null;
            Clouds.Calm();
        }
    }
}
