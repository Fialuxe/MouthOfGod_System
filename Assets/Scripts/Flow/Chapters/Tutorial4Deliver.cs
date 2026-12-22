using System;
using MouthOfGod.Food;
using MouthOfGod.Village;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// チュートリアル 4「場所で変わる・届ける」（シナリオブック S6）です。
    /// 同じ食感を村の前と海の前で試し、場所で食べ物が変わると分かってから、海の人に魚を届けてもらいます。
    /// </summary>
    /// <remarks>生まれる食べ物は、本編と同じ規則で決まります。ここでは決め直しません。</remarks>
    public sealed class Tutorial4Deliver : TutorialChapter
    {
        // 食べ物が落ちるまでの時間に、届いた判定の 1 秒を足しても、余る長さです。
        const float LandingSeconds = 3f;

        [Tooltip("同じ食感を、最初に試してもらうフィールドの ID です（village / mountain / sea / grassland）。")]
        [SerializeField] string firstField = "village";
        [Tooltip("食べ物を届ける先のフィールドの ID です。")]
        [SerializeField] string field = "sea";
        [Tooltip("届けてほしい食べ物です。食べ物の Prefab を入れます。")]
        [SerializeField] GameObject wantedFood;

        [Header("声（空なら字幕だけ）")]
        [SerializeField] AudioClip atVillageVoice;
        [SerializeField] AudioClip villageHintVoice;
        [SerializeField] AudioClip troubledVoice;
        [SerializeField] AudioClip goToSeaVoice;
        [SerializeField] AudioClip createHereVoice;
        [SerializeField] AudioClip faceVoice;
        [SerializeField] AudioClip missedVoice;
        [SerializeField] AudioClip whereTheyCallVoice;
        [SerializeField] AudioClip awaitsVoice;

        protected override async Awaitable Run()
        {
            StartFeeling();
            Clouds.Glow();
            bool isDelivered = await TasteAtFirstField() && await TasteAtSea() && await DeliverToSea();
            if (isDelivered) await SayBack();
            else await SayMoveOn();

            HideGuides();
            await Miko.Say("Go where they call, and create what they need.", whereTheyCallVoice);
            if (isDelivered) await Miko.Say("Now you are a true god. The village awaits you.", awaitsVoice);
        }

        // 村の前で 1 つ生んだら true、時間切れなら false を返します。
        async Awaitable<bool> TasteAtFirstField()
        {
            using var watch = new FoodWatch();
            // まだだれも欲しがっていないので、落ちた物で驚かせないようにします。
            WrongFoodReactions.ForChapter = WrongFoodReaction.None;
            Field first = Field.Get(firstField);
            Miko.Follow();
            Miko.SayNow("Stand before the village, and taste a cloud.", atVillageVoice);
            while (!GaveUp)
            {
                if (!await WaitToStandAt(first, () => watch.HasFood, FootprintsHint, VillageHint)) return false;
                GameObject food = await WaitForFood(watch, new[] { PressHint, GoOnHint }, SayStandBeforeVillage);
                if (food == null) return false;
                await SayName($"Here, that feel becomes the {food.name}.", food);
                if (watch.TakenFrom == firstField) return true;
                SayStandBeforeVillage();
            }
            return false;
        }

        // 海の前で魚を 1 つ生んだら true、時間切れなら false を返します。
        // 頼まれる前に試してもらうので、同じ食感が別の食べ物になることを、間違える心配なしに確かめられます。
        async Awaitable<bool> TasteAtSea()
        {
            using var watch = new FoodWatch();
            Field target = Field.Get(field);
            target.Glow(true);
            await SayUntilFoodIsBorn(watch, "Now, go to the sea.", goToSeaVoice);

            bool isToldToCreate = false;
            while (!GaveUp)
            {
                if (!await WaitToStandAt(target, () => watch.HasFood, FootprintsHint, GlowingPlaceHint)) return false;
                if (!isToldToCreate && !watch.HasFood)
                {
                    isToldToCreate = true;
                    Miko.SayNow("Now, create it here.", createHereVoice);
                }
                GameObject food = await WaitForFood(watch, new[] { PressHint, GoOnHint }, SayGoToGlowingPlace);
                if (food == null) return false;
                if (food == wantedFood)
                {
                    await SayName($"Here, that feel becomes the {food.name}.", food);
                    return true;
                }
                SayGoToGlowingPlace();
            }
            return false;
        }

        // 魚が海に届いたら true、時間切れなら false を返します。
        async Awaitable<bool> DeliverToSea()
        {
            // 頼む前に届いた魚を数えないよう、記録を新しく始めます。
            using var watch = new FoodWatch();
            bool IsDelivered() => watch.HasDelivered(field, wantedFood);

            // 間違えるとどうなるかを、ここで覚えてもらいます。村人は、また欲しがるときに起き上がります。
            WrongFoodReactions.ForChapter = WrongFoodReaction.Fire | WrongFoodReaction.Collapse;
            Field target = Field.Get(field);
            target.Want(wantedFood);
            target.Glow(true);

            await SayUntilFoodIsBorn(watch, "Oh, the people by the sea are troubled. They want fish.", troubledVoice);

            bool isToldToFace = false;
            while (!GaveUp)
            {
                if (!await WaitToStandAt(target, () => watch.HasFood, FootprintsHint, GlowingPlaceHint)) return false;
                if (!isToldToFace && !watch.HasFood)
                {
                    isToldToFace = true;
                    Miko.SayNow("Face the one who wants it, and create the fish.", faceVoice);
                }
                GameObject food = await WaitForFood(watch, new[] { PressHint, GoOnHint }, SayGoToGlowingPlace, stop: IsDelivered);
                if (IsDelivered()) return true;
                if (food == null) return false;

                float bornAt = Time.time;
                bool isWanted = food == wantedFood;
                if (!isWanted) SayGoToGlowingPlace();

                float landingLeft = Mathf.Max(0.01f, LandingSeconds - (Time.time - bornAt));
                if (await Wait.Until(IsDelivered, landingLeft)) return true;
                target.Want(wantedFood); // 違う物が届いて倒れた人がいたら、起き上がってまた欲しがります。
                if (isWanted) Miko.SayNow("Not quite. Face the one who wants it.", missedVoice);
            }
            return false;
        }

        Awaitable SayBack()
        {
            var item = wantedFood.GetComponent<FoodItem>();
            return Miko.Say(item.BackLine, item.BackVoice);
        }

        Hint VillageHint => new Hint("The village is before you, on the left.", villageHintVoice);

        void SayStandBeforeVillage() => Miko.SayNow(VillageHint.Text, VillageHint.Voice);

        // 指定した場所の前に立つか、stop が満たされるまで、足あとを出して待ちます。時間切れなら false を返します。
        async Awaitable<bool> WaitToStandAt(Field place, Func<bool> stop, params Hint[] hints)
        {
            bool IsOver() => Player.Field == place.Id || stop();
            if (IsOver()) return true;
            place.Footprint(true);
            bool isOver = await WaitWithHints(IsOver, hints);
            place.Footprint(false);
            return isOver;
        }

        void HideGuides()
        {
            Field.Get(firstField).Footprint(false);
            Field target = Field.Get(field);
            target.Footprint(false);
            target.Glow(false);
            Miko.Stay();
        }

        protected override void CleanUp()
        {
            base.CleanUp();
            WrongFoodReactions.ForChapter = null;
            HideGuides();
        }
    }
}
