using MouthOfGod.Village;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>チュートリアル 4「届ける」（シナリオブック S6）です。海の前まで歩き、魚を海に届けてもらいます。</summary>
    /// <remarks>生まれる食べ物は、本編と同じ規則で決まります。ここでは決め直しません。</remarks>
    public sealed class Tutorial4Deliver : TutorialChapter
    {
        // 食べ物が落ちるまでの時間に、届いた判定の 1 秒を足しても、余る長さです。
        const float LandingSeconds = 3f;

        [Tooltip("食べ物を届ける先のフィールドの ID です（village / mountain / sea / grassland）。チュートリアル 3 の Field と同じにします。")]
        [SerializeField] string field = "sea";
        [Tooltip("届けてほしい食べ物です。食べ物の Prefab を入れます。")]
        [SerializeField] GameObject wantedFood;

        [Header("声（空なら字幕だけ）")]
        [SerializeField] AudioClip goToSeaVoice;
        [SerializeField] AudioClip footprintsVoice;
        [SerializeField] AudioClip sameFeelHereVoice;
        [SerializeField] AudioClip waitForFishVoice;
        [SerializeField] AudioClip faceVoice;
        [SerializeField] AudioClip notYetVoice;
        [SerializeField] AudioClip soCloseVoice;
        [SerializeField] AudioClip splendidVoice;
        [SerializeField] AudioClip whereTheyCallVoice;
        [SerializeField] AudioClip awaitsVoice;

        protected override async Awaitable Run()
        {
            Foods.Clear(); // 前の場面の食べ物が、あとから届かないようにします。

            // チュートリアル 3 で魚がもう海に届いていたら、歩く所を飛ばして締めくくります。
            bool isDelivered = Memory.Contains(Tutorial3Recognize.DeliveredEarly);
            if (!isDelivered)
            {
                using var watch = new FoodWatch();
                isDelivered = await DeliverToSea(watch);
                if (isDelivered) await Miko.Say("Splendid!", splendidVoice);
                else await SayMoveOn();
            }

            Field target = Field.Get(field);
            target.Footprint(false);
            target.Glow(false);
            Miko.Stay();
            await Miko.Say("Go where they call, and create what they need.", whereTheyCallVoice);
            if (isDelivered) await Miko.Say("Now you are a true god. The village awaits you.", awaitsVoice);
        }

        // 魚が海に届いたら true、時間切れなら false を返します。
        async Awaitable<bool> DeliverToSea(FoodWatch watch)
        {
            // 間違えるとどうなるかを、ここで覚えてもらいます。村人は、また欲しがるときに起き上がります。
            WrongFoodReactions.ForChapter = WrongFoodReaction.Fire | WrongFoodReaction.Collapse;

            Field target = Field.Get(field);
            target.Want(wantedFood);
            target.Glow(true);
            Miko.Follow();

            if (Player.Field != field) Miko.SayNow("Now, go to the sea.", goToSeaVoice);
            if (!await WaitToStandAtSea(target)) return false;
            string here = "Here, that same feel brings fish.";
            AudioClip hereVoice = sameFeelHereVoice;
            if (!Memory.Contains(AppleCreated))
            {
                here = "Here, wait for the fish. It comes late.";
                hereVoice = waitForFishVoice;
            }
            await SayUntilFoodIsBorn(watch, here, hereVoice);
            if (!watch.HasFood) Miko.SayNow("Face the one who wants it, and create the fish.", faceVoice);

            bool IsDelivered() => watch.HasDelivered(field, wantedFood);
            while (!GaveUp)
            {
                GameObject food = await WaitForFood(watch, ButtonHints, stop: IsDelivered);
                if (IsDelivered()) return true;
                if (food == null) return false;

                bool isWanted = food == wantedFood;
                bool isAtSea = Player.Field == field;
                if (!isWanted && isAtSea) Miko.SayNow("Not yet. Wait a little longer.", notYetVoice);
                else if (!isWanted) SayGoToGlowingPlace();

                if (await Wait.Until(IsDelivered, LandingSeconds)) return true;
                target.Want(wantedFood); // 違う物が届いて倒れた人がいたら、起き上がってまた欲しがります。
                if (isWanted) Miko.SayNow("So close! Let it fall beside the one who wants it.", soCloseVoice);
                else if (!isAtSea && !await WaitToStandAtSea(target)) return false;
            }
            return false;
        }

        // 海の前に立つまで、足あとを出して待ちます。時間切れなら false を返します。
        async Awaitable<bool> WaitToStandAtSea(Field target)
        {
            if (Player.Field == field) return true;
            target.Footprint(true);
            bool isThere = await WaitWithHints(() => Player.Field == field,
                new Hint("Follow the footprints to the sea.", footprintsVoice),
                GlowingPlaceHint);
            target.Footprint(false);
            return isThere;
        }

        protected override void CleanUp()
        {
            WrongFoodReactions.ForChapter = null;
            Field target = Field.Get(field);
            target.Footprint(false);
            target.Glow(false);
            Miko.Stay();
            Clouds.Calm();
        }
    }
}
