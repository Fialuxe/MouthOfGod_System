using System;
using System.Collections;
using System.Collections.Generic;
using MouthOfGod.Amaze;
using MouthOfGod.Village;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// A MAZE. 応募用の映像の台本です。場面ごとに、舞台を動かして撮ります。
    /// </summary>
    /// <remarks>
    /// <para>
    /// 時刻はすべて拍で書きます。1 拍は 0.5 秒です。
    /// 噛む・吐く・割れるを拍に置くと、あとから付ける音楽とそろいます。
    /// </para>
    /// <para>
    /// 場面は、どれも読み込んだばかりのシーンから始まります。
    /// そのため、直した場面だけを撮り直せます。
    /// </para>
    /// </remarks>
    public sealed class AmazeFilm : MonoBehaviour
    {
        private const float SecondsPerBeat = 0.5f;
        private const float BiteSeconds = 0.1f;
        private const float GiftStartDegrees = 90f;
        private const float ToothHalfHeight = 0.02f;
        private const float FeelingLight = 0.15f; // 閉じた口の中で、フォークの形がやっと分かる明るさです。

        private const string Village = "village";
        private const string Sea = "sea";
        private const string Grassland = "grassland";
        private const string Mountain = "mountain";

        private static readonly Color Milk = new Color(1f, 0.97f, 0.9f);
        private static readonly Color Yolk = new Color(1f, 0.83f, 0.1f);
        private static readonly Color Gum = new Color(1f, 0.36f, 0.45f);
        private static readonly Color Blood = new Color(0.72f, 0.04f, 0.1f);
        private static readonly Color Sky = new Color(0.45f, 0.83f, 0.95f);
        private static readonly Color Night = new Color(0.05f, 0.05f, 0.16f);
        private static readonly Color Violet = new Color(0.33f, 0.2f, 0.55f);

        // 口の座標での、フォークの位置と向きです。
        private static readonly Vector3 ForkOutside = new Vector3(-0.75f, 0.12f, 1.25f);
        private static readonly Quaternion ForkFromSide = Quaternion.Euler(8f, 150f, 0f); // 正面からだと柄が隠れ、フォークに見えません。
        private static readonly Vector3 ForkOnTongue = new Vector3(0f, -0.1f, -0.12f);
        private static readonly Quaternion ForkIntoMouth = Quaternion.Euler(8f, 180f, 0f);

        // カメラの座標で、柄が左、先が右になる向きです。
        private static readonly Quaternion ForkAcrossView =
            Quaternion.LookRotation(new Vector3(1f, 0.1f, -0.2f), new Vector3(0f, 1f, -1f));

        private static readonly Vector3 MoonAtEnd = new Vector3(0.62f, 0.98f, -0.2f);

        private static readonly Vector2 Middle = new Vector2(0.5f, 0.52f);
        private static readonly Vector2 BetweenTeeth = new Vector2(0.56f, 0.3f);

        [SerializeField]
        private AmazeStage _stage;

        [SerializeField]
        private FilmRecorder _recorder;

        [SerializeField]
        [Tooltip("神の口を殺した月です。神話の場面だけで出します。")]
        private Transform _moon;

        [SerializeField]
        [Tooltip("月の眉です。怒ると内側へ傾きます。左、右の順に入れます。")]
        private Transform[] _moonBrows = new Transform[0];

        [SerializeField]
        [Tooltip("フォークで刺す雲です。")]
        private GameObject _looseCloud;

        private float _startedAt;
        private float _moonSize;

        private float Beat => (Time.time - _startedAt) / SecondsPerBeat;

        /// <summary>場面の名前を、映像に並べる順で返します。</summary>
        public static IReadOnlyList<string> ShotNames { get; } = new[]
        {
            "hook", "title", "realback", "play", "places", "wrong", "myth", "gift", "end",
        };

        /// <summary>1 つの場面を、始めから終わりまで動かします。</summary>
        /// <param name="shotName"><see cref="ShotNames"/> のどれかです。</param>
        /// <returns>場面が終わるまで続くコルーチンです。</returns>
        /// <exception cref="ArgumentException">知らない名前の場合。</exception>
        public IEnumerator PlayShot(string shotName)
        {
            _startedAt = Time.time;
            _moonSize = _moon.localScale.x;
            UnityEngine.Random.InitState(720);
            _stage.Headline.ClearMessage();
            _stage.Caption.ClearMessage();
            _stage.Fork.gameObject.SetActive(false);
            _moon.gameObject.SetActive(false);
            _looseCloud.SetActive(false);
            _stage.PaintBackdrop(Sky, Milk);
            switch (shotName)
            {
                case "hook": return PlayHook();
                case "title": return PlayTitle();
                case "realback": return PlayRealBackground();
                case "play": return PlayOneWish();
                case "places": return PlayPlaces();
                case "wrong": return PlayWrong();
                case "myth": return PlayMyth();
                case "gift": return PlayGift();
                case "end": return PlayEnd();
                default: throw new ArgumentException($"場面「{shotName}」はありません。", nameof(shotName));
            }
        }

        // 1. つかみ。説明より先に、口から牛を出します。
        private IEnumerator PlayHook()
        {
            GameObject cow = _stage.FindFood("cow");
            LookAtFieldFromMouth(Grassland, distance: 1.02f, height: 0.6f);
            _stage.Mouth.Open = 0.15f;
            StartCoroutine(OpenMouth(beats: 2.5f, amount: 1f));
            _recorder.MarkCue("open");
            yield return WaitUntilBeat(2.5f);
            ShowBetweenTeeth("THIS IS\nYOUR MOUTH.", Milk);
            yield return WaitUntilBeat(6f);
            yield return Bite();
            VillagerMood herder = _stage.OpenWish(Grassland, cow);
            Vector3 herderPosition = herder.transform.position;
            LookFromMouthAtFace(herder, distance: 0.36f, height: 0.1f);
            yield return WaitUntilBeat(7f);
            StartCoroutine(OpenMouth(beats: 0.6f, amount: 1f));
            _recorder.MarkCue("open");
            yield return WaitUntilBeat(7.5f);
            ShowBelow("THIS VILLAGER PRAYS FOR A COW.", Milk);
            yield return WaitUntilBeat(10f);
            yield return Bite();
            LookAtFieldFromMouth(Grassland, distance: 1.02f, height: 0.6f);
            yield return WaitUntilBeat(12f);
            StartCoroutine(OpenMouth(beats: 0.4f, amount: 1f));
            Spit(cow, herderPosition);
            _recorder.MarkCue("moo");
            yield return WaitUntilBeat(16f);
            LookAtHappyFace(herder);
            ShowBelow("YOU JUST SPAT OUT A COW.", Yolk);
            yield return WaitUntilBeat(20f);
        }

        // 2. 題名。口の外に出て、初めて全身（口だけ）を見せます。
        private IEnumerator PlayTitle()
        {
            _stage.PaintBackdrop(Yolk, Gum);
            _stage.PlaceMouth(new Vector3(0f, 0.72f, -0.1f), new Vector3(0f, 0.72f, -3f), scale: 1.05f);
            StartCoroutine(MoveOutsideCamera(
                new Vector3(0f, 0.8f, -1.9f), new Vector3(0f, 0.8f, -2.55f), new Vector3(0f, 0.83f, 0f), 42f, beats: 10f));
            _recorder.MarkCue("choir");
            StartCoroutine(OpenMouth(beats: 1f, amount: 1f));
            _stage.PlaceText(_stage.Headline, new Vector2(0.5f, 0.89f), new Vector2(0.94f, 0.2f));
            _stage.PlaceText(_stage.Caption, new Vector2(0.5f, 0.12f), new Vector2(0.9f, 0.18f));
            yield return WaitUntilBeat(1f);
            _stage.Headline.ShowMessage("MOUTH OF GOD", Milk);
            _recorder.MarkCue("title");
            yield return WaitUntilBeat(4f);
            _stage.Caption.ShowMessage("A VR GAME YOU PLAY\nWITH YOUR ACTUAL MOUTH", Milk);
            _recorder.MarkCue("text");
            yield return WaitUntilBeat(8.5f);
            yield return Bite();
            yield return WaitUntilBeat(10f);
        }

        // 題名の次に入れる実写の、後ろに敷く背景です。切り抜いた人を、組み立てるときに重ねます。
        private IEnumerator PlayRealBackground()
        {
            HideMouth();
            _stage.PaintBackdrop(Yolk, Gum);
            _stage.LookFromOutside(new Vector3(0f, 12f, -2f), new Vector3(0f, 12f, 0f), 42f);
            ShowAbove("YES. YOUR ACTUAL MOUTH.", Milk);
            yield return WaitUntilBeat(16f);
        }

        // 3. 遊び方。1 人の願いを、刺す・含む・感じる・押す・生まれるの順に、通しで見せます。
        private IEnumerator PlayOneWish()
        {
            ForkProp fork = _stage.Fork;
            GameObject shrimp = _stage.FindFood("shrimp");
            VillagerMood asker = _stage.OpenWish(Sea, shrimp);
            LookFromMouthAtFace(asker, distance: 0.46f, height: 0.2f);
            StartCoroutine(OpenMouth(beats: 0.6f, amount: 1f));
            _recorder.MarkCue("open");
            ShowBelow("THIS ONE PRAYS FOR A SHRIMP.", Milk);
            yield return WaitUntilBeat(4f);
            yield return Bite();
            yield return WaitUntilBeat(5f);

            yield return StabCloud(fork, startBeat: 5f);
            LookFromMouthAtFace(asker, distance: 0.46f, height: 0.2f);
            _stage.Mouth.Open = 1f;
            Transform mouth = _stage.Mouth.transform;
            ShowAbove("NOW PUT IT IN YOUR MOUTH.", Yolk);
            fork.ScaleCloud(0.5f);
            StartCoroutine(FollowMouth(
                fork.transform, mouth, value => Vector3.Lerp(ForkOutside, ForkOnTongue, value), ForkFromSide, 3f));
            yield return WaitUntilBeat(14f);
            yield return Bite();
            fork.HasCloud = false;

            // 口の中では見えない先の動きを、ここだけ大きく見せます。
            yield return WaitUntilBeat(15f);
            StageTipCloseUp(fork);
            ShowAbove("A MOTOR KEEPS CHANGING\nTHE YELLOW PART.", Yolk);
            yield return FeelTexture("AT SEA, HARD MEANS SHELL.", "shell", fullness: 1f, startBeat: 16f);
            yield return FeelTexture("SPRINGY MEANS SHRIMP.", "shrimp", fullness: 0.5f, startBeat: 18.5f);
            yield return FeelTexture("FLOPPY MEANS FISH.", "fish", fullness: 0f, startBeat: 21f);
            yield return WaitUntilBeat(24f);

            _stage.Caption.ClearMessage();
            _stage.Headline.ClearMessage();
            fork.gameObject.SetActive(false);
            _stage.PaintBackdrop(Sky, Milk);
            _stage.Mouth.Open = 0f;
            LookFromMouthAtFace(asker, distance: 0.46f, height: 0.2f);
            ShowMiddle("YOU CAN'T LOOK.\nYOU HAVE TO FEEL IT.", Milk);
            _recorder.MarkCue("dark");
            yield return WaitUntilBeat(26.5f);

            // 食感を待つ迷いを伝えるため、暗い舌の上で、先がふくらむ形だけを見せます。
            fork.gameObject.SetActive(true);
            _stage.Mouth.InnerLight = FeelingLight;
            Coroutine holding = StartCoroutine(FollowMouth(fork.transform, mouth, _ => ForkOnTongue, ForkIntoMouth, 6f));
            yield return GuessTexture("HARD. NOT YET.", "firm", fullness: 1f, Milk);
            yield return WaitUntilBeat(28.5f);
            yield return GuessTexture("FLOPPY. NOT YET.", "limp", fullness: 0f, Milk);
            yield return WaitUntilBeat(30.5f);
            yield return GuessTexture("SPRINGY! THAT'S SHRIMP!", "springy", fullness: 0.5f, Yolk);
            yield return WaitUntilBeat(32.5f);
            StopCoroutine(holding);
            _stage.Mouth.InnerLight = 0f;
            yield return PressButton(fork, endBeat: 37f);

            _stage.Headline.ClearMessage();
            _stage.PaintBackdrop(Sky, Milk);
            _stage.Mouth.Open = 0f;
            LookFromMouthAtFace(asker, distance: 0.46f, height: 0.2f);
            StartCoroutine(OpenMouth(beats: 0.5f, amount: 1f));
            _recorder.MarkCue("pull");
            StartCoroutine(FollowMouth(
                fork.transform, mouth, value => ForkOnTongue + new Vector3(0.6f, -0.9f, 1.4f) * value, ForkIntoMouth, 0.8f));
            yield return WaitUntilBeat(38f);
            fork.gameObject.SetActive(false);
            Spit(shrimp, _stage.GetSpotOnlyFor(asker));
            yield return WaitUntilBeat(42.5f);
            LookAtHappyFace(asker);
            ShowBelow("PRAYER ANSWERED.", Yolk);
            yield return WaitUntilBeat(47f);
        }

        private IEnumerator GuessTexture(string guess, string cue, float fullness, Color color)
        {
            _stage.Fork.Fullness = fullness;
            ShowAbove(guess, color);
            _recorder.MarkCue(cue);
            yield return null;
        }

        private IEnumerator PressButton(ForkProp fork, float endBeat)
        {
            HideMouth();
            _stage.PaintBackdrop(Yolk, Gum);
            fork.transform.SetPositionAndRotation(
                new Vector3(0f, 1.6f, 0f), Quaternion.LookRotation(new Vector3(1f, 0.12f, -0.25f), new Vector3(0f, 1f, -1f)));
            Vector3 button = fork.ButtonPosition;
            _stage.LookFromOutside(button + new Vector3(0.02f, 0.07f, -0.2f), button + new Vector3(0.02f, 0f, 0f), 34f);
            ShowAbove("FEELS RIGHT? PRESS!", Milk);
            _recorder.MarkCue("press");
            yield return Tween(2.6f, value => fork.ScaleButton(1f + 0.35f * Mathf.Abs(Mathf.Sin(value * Mathf.PI * 2f))));
            fork.ScaleButton(0.55f);
            _stage.ShakeView(1f);
            _recorder.MarkCue("stab");
            ShowAbove("SPIT!", Yolk);
            yield return WaitUntilBeat(endBeat);
            fork.ScaleButton(1f);
        }

        private IEnumerator StabCloud(ForkProp fork, float startBeat)
        {
            HideMouth();
            _stage.LookFromOutside(new Vector3(0.02f, 1.6f, -0.78f), new Vector3(0f, 1.6f, 0f), 34f);
            fork.gameObject.SetActive(true);
            fork.HasCloud = false;
            _looseCloud.SetActive(true);
            _looseCloud.transform.position = new Vector3(0.2f, 1.6f, 0f);
            var waiting = new Vector3(-0.02f, 1.57f, 0f);
            var stabbed = new Vector3(0.17f, 1.59f, 0f);
            fork.transform.SetPositionAndRotation(waiting, Quaternion.LookRotation(new Vector3(1f, 0.12f, -0.25f), new Vector3(0f, 1f, -1f)));
            ShowAbove("STAB A CLOUD WITH THE FORK.", Yolk);
            StartCoroutine(Tween(3f, value => fork.Fullness = 0.5f + 0.5f * Mathf.Cos(value * Mathf.PI * 4f)));
            yield return WaitUntilBeat(startBeat + 2.1f);
            yield return Tween(0.4f, value => fork.transform.position = Vector3.Lerp(waiting, stabbed, value * value));
            _recorder.MarkCue("stab");
            _looseCloud.SetActive(false);
            fork.HasCloud = true;
            _stage.ShakeView(0.8f);
            _stage.PlaceText(_stage.Caption, new Vector2(0.5f, 0.15f), new Vector2(0.92f, 0.2f));
            _stage.Caption.ShowMessage("CLOUDS TURN INTO FOOD.", Milk);
            yield return WaitUntilBeat(startBeat + 5.5f);
            _stage.Caption.ClearMessage();
        }

        private void StageTipCloseUp(ForkProp fork)
        {
            HideMouth();
            _stage.PaintBackdrop(Gum, Blood);
            _stage.LookFromOutside(new Vector3(0f, 1.6f, -0.36f), new Vector3(0f, 1.6f, 0f), 34f);
            fork.transform.SetPositionAndRotation(
                new Vector3(-0.03f, 1.602f, 0f), ForkAcrossView);
        }

        // フォークや食べ物だけを撮るときに、口をどかします。奥へ向けておくと、口の中の暗さが物にかかりません。
        private void HideMouth()
        {
            _stage.PlaceMouth(new Vector3(0f, -20f, 60f), new Vector3(0f, -20f, 0f), scale: 1f);
        }

        // 4. 場所。食感が同じでも、場所が違えば別の食べ物になります。組み合わせは、食べ物の Prefab の Births と同じです。
        private IEnumerator PlayPlaces()
        {
            HideMouth();
            ForkProp fork = _stage.Fork;
            fork.gameObject.SetActive(true);
            fork.HasCloud = false;
            fork.Fullness = 0.5f;
            (string Field, string Equation, string Food)[] places =
            {
                (Sea, "SPRINGY + SEA = SHRIMP.", "shrimp"),
                (Mountain, "SPRINGY + MOUNTAIN = MUSHROOM.", "mushroom"),
                (Grassland, "SPRINGY + MEADOW = PIG.", "pig"),
                (Village, "SPRINGY + VILLAGE = CARROT.", "carrot"),
            };
            HoldForkOverField(fork, places[0].Field);
            ShowAbove("SAME FEEL. NEW PLACE. NEW FOOD.", Yolk);
            for (int i = 0; i < places.Length; i++)
            {
                float startBeat = 3f + i * 3.5f;
                yield return WaitUntilBeat(startBeat);
                HoldForkOverField(fork, places[i].Field);
                _recorder.MarkCue("place");
                yield return FeelTexture(places[i].Equation, places[i].Food, fullness: 0.5f, startBeat, beats: 3.4f);
            }

            yield return WaitUntilBeat(17f);
        }

        // 場所を後ろに見せながら、フォークを画面の同じ位置に保ちます。
        private void HoldForkOverField(ForkProp fork, string field)
        {
            Vector3 center = GetFieldCenter(field);
            _stage.LookFromOutside(center.normalized * 1.75f + Vector3.up * 0.75f, center * 0.9f + Vector3.up * 0.16f, 34f);
            Transform view = _stage.Camera.transform;
            fork.transform.SetPositionAndRotation(
                view.TransformPoint(new Vector3(-0.03f, 0.002f, 0.36f)), view.rotation * ForkAcrossView);
        }

        // 5. 外れ。小さな間違いから始め、火事と割れる絵馬でいちばん大きくします。
        private IEnumerator PlayWrong()
        {
            LookAtFieldFromMouth(Sea, distance: 1.02f, height: 0.6f);
            _stage.Mouth.Open = 0f;
            ShowMiddle("SOMETIMES YOU GUESS WRONG.", Milk);
            yield return WaitUntilBeat(3f);
            yield return SpitWrongFood(Sea, wished: "shrimp", given: "shell", "NOT A SHRIMP.", startBeat: 3f);
            yield return SpitWrongFood(Village, wished: "pumpkin", given: "carrot", "REALLY NOT A PUMPKIN.", startBeat: 7f);

            PutOutFires();
            VillagerMood herder = _stage.OpenWish(Grassland, _stage.FindFood("cow"));
            LookFromMouthAtFace(herder, distance: 0.46f, height: 0.2f);
            StartCoroutine(OpenMouth(beats: 0.6f, amount: 1f));
            _recorder.MarkCue("open");
            ShowBelow("THIS ONE PRAYS FOR A COW.", Milk);
            yield return WaitUntilBeat(15f);
            yield return Bite();
            yield return WaitUntilBeat(16f);
            StartCoroutine(OpenMouth(beats: 0.4f, amount: 1f));
            Spit(_stage.FindFood("pig"), _stage.GetSpotOnlyFor(herder));
            _recorder.MarkCue("oink");
            yield return WaitUntilBeat(16.4f);
            ShowBelow("PRETTY SURE THIS IS A COW.", Milk);
            yield return WaitUntilBeat(19.5f);
            yield return BurnField(herder);

            _startedAt = Time.time;
            _stage.Mouth.Open = 0f;
            LookFromMouthAtFace(herder, distance: 0.46f, height: 0.2f);
            ShowMiddle("EVEN GODS MAKE MISTAKES.", Milk);
            yield return WaitUntilBeat(3.5f);
        }

        // 前の失敗の火が奥に見えると、豚の落ちが先に分かります。
        private static void PutOutFires()
        {
            foreach (WrongFoodFire fire in FindObjectsByType<WrongFoodFire>(FindObjectsSortMode.None))
            {
                foreach (ParticleSystem flames in fire.GetComponentsInChildren<ParticleSystem>())
                {
                    flames.Stop(withChildren: true, ParticleSystemStopBehavior.StopEmittingAndClear);
                }
            }
        }

        // 空は、落ちを先に知らせないように、火が上がってから赤くします。
        private IEnumerator BurnField(VillagerMood herder)
        {
            HideMouth();
            Vector3 feet = herder.transform.position;
            Vector3 side = _stage.GetClearViewDirection(herder, distance: 0.6f);
            _stage.LookFromOutside(feet + side * 0.58f + Vector3.up * 0.3f, feet + Vector3.up * 0.11f, 36f);
            _stage.Headline.Layer = TextLayer.InFront;
            _stage.PlaceText(_stage.Headline, new Vector2(0.5f, 0.88f), new Vector2(0.9f, 0.2f));
            _stage.Headline.ShowMessage("THEY ASKED FOR A COW.\nYOU SENT A PIG.", Milk);
            Time.timeScale = 0.6f;
            yield return WaitForRealBeats(1.5f);
            _stage.PaintBackdrop(Blood, new Color(1f, 0.45f, 0.1f));
            yield return WaitForRealBeats(3f);
            _stage.Headline.ShowMessage("OH NO! THAT'S NOT\nWHAT THEY WANTED!", Yolk);
            _recorder.MarkCue("oh no");
            yield return WaitForRealBeats(2.5f);
            Time.timeScale = 1f;
            yield return WaitForRealBeats(2f);
        }

        // 6. なぜ口なのか。日本書紀の保食神は、口から出した食べ物で客をもてなし、その客に殺されました。
        private IEnumerator PlayMyth()
        {
            _stage.StopDeliveries();
            _stage.PaintBackdrop(new Color(1f, 0.55f, 0.35f), Milk);
            LookAtFloatingMouth(Sea, mouthOpen: 0f);
            ShowAbove("WHY A MOUTH?", Milk);
            StartCoroutine(Tween(2.4f, value => _stage.Mouth.Open = 0.28f * Mathf.Abs(Mathf.Sin(value * Mathf.PI * 3f))));
            Vector3 dinnerPlace = SeatMoonBesideMouth();
            yield return WaitUntilBeat(3f);
            ShowAbove("IN A JAPANESE MYTH, A GODDESS\nFED HER GUEST FROM HER MOUTH.", Milk);
            string[] dishes = { "rice", "fish", "sheep" };
            for (int i = 0; i < dishes.Length; i++)
            {
                yield return WaitUntilBeat(5f + i * 1.5f);
                StartCoroutine(OpenMouth(beats: 0.3f, amount: 0.8f));
                Spit(_stage.FindFood(dishes[i]), dinnerPlace);
                StartCoroutine(FrownMoonGradually(from: i / 3f, to: (i + 1) / 3f));
            }

            yield return WaitUntilBeat(10f);
            yield return KillGoddess(startBeat: 10f);
            _stage.PlaceText(_stage.Headline, Middle, new Vector2(0.84f, 0.36f));
            _stage.Headline.ShowMessage("NOW THE VILLAGERS NEED\nA NEW MOUTH. YOURS.", Yolk);
            _recorder.MarkCue("job");
            yield return WaitUntilBeat(22f);
        }

        private IEnumerator KillGoddess(float startBeat)
        {
            _stage.PaintBackdrop(Night, Violet);
            var moonSeat = new Vector3(0.5f, 0.78f, -0.15f);
            _moon.gameObject.SetActive(true);
            _moon.SetPositionAndRotation(moonSeat, Quaternion.identity);
            _moon.localScale = Vector3.one * _moonSize;
            _stage.PlaceMouth(new Vector3(-0.42f, 0.74f, 0f), new Vector3(0.1f, 0.8f, -2f), scale: 0.75f);
            _stage.Mouth.Open = 0.3f;
            StartCoroutine(MoveOutsideCamera(
                new Vector3(0f, 0.8f, -2.4f), new Vector3(0f, 0.8f, -2.1f), new Vector3(0f, 0.8f, 0f), 42f, beats: 14f));
            ShowAbove("HER GUEST, THE MOON,\nFOUND IT GROSS.", Milk);
            _recorder.MarkCue("moon");
            yield return WaitUntilBeat(startBeat + 1.5f);
            FrownMoon(1f);
            yield return WaitUntilBeat(startBeat + 4.4f);
            _stage.Headline.ClearMessage();
            Vector3 lips = _stage.Mouth.transform.position;
            Vector3 hit = lips + new Vector3(0.36f, 0.02f, -0.1f);
            yield return Tween(0.6f, value => _moon.position = Vector3.LerpUnclamped(moonSeat, hit, value * value * value * 2.2f - 1.2f * value));
            _stage.PaintBackdrop(Milk, Gum);
            ShowAbove("HE KILLED HER.", Gum);
            _recorder.MarkCue("killed");
            _stage.Mouth.Open = 0f;
            _stage.ShakeView(4f);
            yield return Tween(0.3f, _ => { });
            _stage.PaintBackdrop(Night, Violet);
            StartCoroutine(Tween(2f, value => _moon.position = Vector3.Lerp(hit, moonSeat, value)));
            StartCoroutine(Tween(3f, value =>
            {
                _stage.Mouth.transform.position = lips + new Vector3(-0.3f * value, 0.25f * value - value * value * 2.2f, 0f);
                _stage.Mouth.transform.rotation *= Quaternion.Euler(0f, 0f, 150f * Time.deltaTime);
            }));
            yield return WaitUntilBeat(startBeat + 8f);
            _moon.gameObject.SetActive(false);
        }

        // 客の月を、口の隣に座らせます。返すのは、料理を落とす、月のすぐ手前の地面です。
        private Vector3 SeatMoonBesideMouth()
        {
            Transform view = _stage.Camera.transform;
            _moon.gameObject.SetActive(true);
            _moon.localScale = Vector3.one * (_moonSize * 0.62f);
            Vector3 seat = _stage.Mouth.transform.position + view.right * 0.46f;
            _moon.SetPositionAndRotation(seat, Quaternion.LookRotation(Vector3.ProjectOnPlane(view.forward, Vector3.up)));
            FrownMoon(0f);
            Vector3 dinner = seat - Vector3.ProjectOnPlane(view.forward, Vector3.up).normalized * 0.4f;
            dinner.y = 0.13f;
            return dinner;
        }

        private IEnumerator FrownMoonGradually(float from, float to)
        {
            return Tween(1f, value => FrownMoon(Mathf.Lerp(from, to, value)));
        }

        private void FrownMoon(float anger)
        {
            for (int i = 0; i < _moonBrows.Length; i++)
            {
                float side = i == 0 ? 1f : -1f;
                _moonBrows[i].localRotation = Quaternion.Euler(0f, 0f, side * Mathf.LerpUnclamped(12f, -28f, anger));
            }
        }

        // 7. 言いたいこと。奪うだけだった口が、与える側に回ります。
        private IEnumerator PlayGift()
        {
            _stage.PaintBackdrop(new Color(1f, 0.75f, 0.6f), Milk);
            StartCoroutine(OrbitInsideMouth(GiftStartDegrees + 25f, GiftStartDegrees, distance: 1.35f, beats: 7f));
            yield return WaitUntilBeat(1f);
            _recorder.MarkCue("breath");
            StartCoroutine(OpenMouth(beats: 4f, amount: 1f));
            yield return WaitUntilBeat(3f);
            _stage.PlaceText(_stage.Headline, Middle, new Vector2(0.62f, 0.3f));
            _stage.Headline.Layer = TextLayer.InFront;
            _stage.PlaceText(_stage.Headline, new Vector2(0.5f, 0.86f), new Vector2(0.8f, 0.2f));
            _stage.Headline.ShowMessage("ALL YOUR LIFE,\nYOUR MOUTH HAS TAKEN.", Milk);
            string[] eaten = { "cow", "pumpkin", "fish", "apple", "shrimp", "carrot", "sheep", "tomato" };
            for (int i = 0; i < eaten.Length; i++)
            {
                StartCoroutine(SwallowFood(eaten[i], startBeat: 3f + i * 0.4f, side: (i % 4 - 1.5f) * 0.2f));
            }

            yield return WaitUntilBeat(7f);
            yield return Bite();
            StartCoroutine(OpenMouthAt(startBeat: 7.8f));
            _stage.Headline.ClearMessage();

            // 台を回りながら、4 つの場所に 1 つずつ配ります。
            (string Field, string Food, float Degrees)[] gifts =
            {
                (Village, "pumpkin", 45f), (Sea, "fish", -45f), (Grassland, "sheep", -135f), (Mountain, "apple", -225f),
            };
            float degrees = GiftStartDegrees;
            for (int i = 0; i < gifts.Length; i++)
            {
                float arrival = 8f + i * 2.5f;
                yield return OrbitInsideMouth(degrees, gifts[i].Degrees, distance: 1.05f, beats: 1f);
                degrees = gifts[i].Degrees;
                yield return WaitUntilBeat(arrival);
                GameObject food = _stage.FindFood(gifts[i].Food);
                Spit(food, _stage.GetSpotOnlyFor(_stage.OpenWish(gifts[i].Field, food)));
                if (i == 0)
                {
                    ShowBelow("HERE, IT GIVES.", Yolk);
                    _recorder.MarkCue("gives");
                }
                else if (i == 2)
                {
                    _stage.Headline.ClearMessage();
                }

                yield return WaitUntilBeat(arrival + 1.5f);
            }

            StartCoroutine(OrbitInsideMouth(degrees, degrees - 60f, distance: 1.35f, beats: 5f));
            yield return WaitUntilBeat(18.5f);
            foreach (string field in new[] { Village, Sea, Grassland, Mountain })
            {
                _stage.GrantWishes(field, count: 4);
            }

            _recorder.MarkCue("bloom");
            yield return WaitUntilBeat(22f);
        }

        private IEnumerator OpenMouthAt(float startBeat)
        {
            yield return WaitUntilBeat(startBeat);
            yield return OpenMouth(beats: 0.4f, amount: 1f);
        }

        // 台の上の食べ物を、口が吸い込みます。
        private IEnumerator SwallowFood(string foodName, float startBeat, float side)
        {
            yield return WaitUntilBeat(startBeat);
            GameObject food = _stage.CreateFoodSample(_stage.FindFood(foodName), size: 0.2f);
            Transform view = _stage.Camera.transform;
            Vector3 from = new Vector3(0f, 0.15f, 0f) + view.right * (side * 1.6f);
            yield return Tween(1.3f, value =>
            {
                Vector3 throat = view.position - view.up * 0.12f + view.forward * 0.12f;
                food.transform.position = Vector3.Lerp(from, throat, value * value) + Vector3.up * (0.12f * Mathf.Sin(value * Mathf.PI));
                food.transform.rotation = Quaternion.Euler(200f * value, 320f * value + side * 300f, 0f);
            });
            Destroy(food);
            _recorder.MarkCue("gulp");
        }

        // 8. 結び。題名と遊び方を残し、最後にげっぷをします。
        private IEnumerator PlayEnd()
        {
            _stage.PaintBackdrop(Gum, Yolk);
            foreach (string field in new[] { Village, Sea, Grassland, Mountain })
            {
                _stage.GrantWishes(field, count: 4);
            }

            _stage.PlaceMouth(new Vector3(0f, 0.7f, 0f), new Vector3(0f, 0.7f, -3f), scale: 0.9f);
            _stage.Mouth.Open = 0.7f;
            StartCoroutine(MoveOutsideCamera(
                new Vector3(0f, 0.8f, -2.5f), new Vector3(0f, 0.8f, -2.25f), new Vector3(0f, 0.72f, 0f), 42f, beats: 24f));
            _stage.PlaceText(_stage.Headline, new Vector2(0.5f, 0.89f), new Vector2(0.94f, 0.2f));
            _stage.Headline.ShowMessage("MOUTH OF GOD", Milk);
            _recorder.MarkCue("title");
            yield return WaitUntilBeat(2f);
            _stage.PlaceText(_stage.Caption, new Vector2(0.5f, 0.12f), new Vector2(0.92f, 0.18f));
            _stage.Caption.ShowMessage("PLAYED IN VR,\nWITH A REAL FORK.", Milk);
            _recorder.MarkCue("text");
            yield return WaitUntilBeat(3.5f);
            ForkProp fork = _stage.Fork;
            fork.gameObject.SetActive(true);
            fork.HasCloud = false;
            StartCoroutine(FollowMouth(
                fork.transform, _stage.Mouth.transform, value => Vector3.Lerp(ForkOutside, ForkOnTongue, value), ForkFromSide, 3f));
            yield return WaitUntilBeat(7f);
            _recorder.MarkCue("last bite");
            yield return Bite();
            fork.gameObject.SetActive(false);
            _stage.Caption.ClearMessage();

            // 口がふくらむ間に、神話の月が、知らん顔で戻ってきます。
            _moon.gameObject.SetActive(true);
            _moon.rotation = Quaternion.identity;
            FrownMoon(1f);
            StartCoroutine(Tween(3f, value => _moon.position = Vector3.Lerp(new Vector3(1.5f, 1.05f, -0.2f), MoonAtEnd, Mathf.SmoothStep(0f, 1f, value))));
            for (int i = 0; i < 3; i++)
            {
                yield return WaitUntilBeat(8f + i);
                _recorder.MarkCue("puff");
                float swell = 0.1f + 0.08f * i;
                yield return Tween(0.7f, value =>
                    _stage.Mouth.transform.localScale = Vector3.one * (0.9f * (1f + swell * Mathf.Sin(value * Mathf.PI))));
            }

            yield return WaitUntilBeat(11.5f);
            _stage.ShakeView(1.5f);
            _stage.Mouth.Open = 0.8f;
            _recorder.MarkCue("burp");
            yield return SpitCowAtMoon();
            StartCoroutine(OpenMouth(beats: 0.5f, amount: 0f));
            _stage.Caption.ShowMessage("EXCUSE ME.", Yolk);
            _recorder.MarkCue("sorry");
            yield return WaitUntilBeat(17.5f);
            _stage.Caption.ClearMessage();
            _stage.Headline.ShowMessage("MOUTH OF GOD", Milk);
            _recorder.MarkCue("last title");
            yield return WaitUntilBeat(24f);
        }

        // 冒頭と同じ牛が、女神を殺した月に当たり、跳ね返って見ている人へ飛びます。
        private IEnumerator SpitCowAtMoon()
        {
            GameObject cow = _stage.CreateFoodSample(_stage.FindFood("cow"), size: 0.42f);
            Vector3 from = _stage.Mouth.transform.position;
            Vector3 hit = MoonAtEnd + new Vector3(-0.2f, 0f, -0.1f);
            yield return Tween(1f, value =>
            {
                cow.transform.position = Vector3.Lerp(from, hit, value) + Vector3.up * (0.12f * Mathf.Sin(value * Mathf.PI));
                cow.transform.rotation = Quaternion.Euler(30f * value, 160f * value, 0f);
            });
            _recorder.MarkCue("moo");
            _recorder.MarkCue("stab");
            _stage.ShakeView(4f);
            FrownMoon(-0.4f);
            _stage.PaintBackdrop(Milk, Yolk);
            yield return Tween(0.3f, _ => { });
            _stage.PaintBackdrop(Gum, Yolk);
            StartCoroutine(Tween(2.4f, value =>
            {
                _moon.position = MoonAtEnd + new Vector3(0.45f * value, 0.35f * value - 2.2f * value * value, 0f);
                _moon.rotation = Quaternion.Euler(0f, 0f, -200f * value);
            }));
            Vector3 lens = _stage.Camera.transform.position + Vector3.forward * 0.2f;
            yield return Tween(1.6f, value =>
            {
                cow.transform.position = Vector3.Lerp(hit, lens, value * value) + Vector3.up * (0.2f * Mathf.Sin(value * Mathf.PI));
                cow.transform.rotation = Quaternion.Euler(30f + 70f * value, 160f + 200f * value, 40f * value);
            });
            Destroy(cow);
            _stage.ShakeView(4f);
        }

        private IEnumerator SpitWrongFood(string field, string wished, string given, string excuse, float startBeat)
        {
            PutOutFires();
            VillagerMood asker = _stage.OpenWish(field, _stage.FindFood(wished));
            _stage.Headline.ClearMessage();
            _stage.Mouth.Open = 0f;
            LookFromMouthAtFace(asker, distance: 0.5f, height: 0.24f);
            yield return WaitUntilBeat(startBeat + 0.3f);
            StartCoroutine(OpenMouth(beats: 0.3f, amount: 1f));
            Spit(_stage.FindFood(given), _stage.GetSpotOnlyFor(asker));
            yield return WaitUntilBeat(startBeat + 1.3f);
            ShowBelow(excuse, Milk);
            yield return WaitUntilBeat(startBeat + 3.8f);
            yield return Bite();
            yield return WaitUntilBeat(startBeat + 4f);
        }

        // 食感と食べ物の対応は、海の Prefab の Births と同じです。
        private IEnumerator FeelTexture(
            string meaning, string foodName, float fullness, float startBeat, float beats = 2.4f)
        {
            yield return WaitUntilBeat(startBeat);
            _stage.Fork.Fullness = fullness;
            _stage.PlaceText(_stage.Caption, new Vector2(0.5f, 0.13f), new Vector2(0.92f, 0.11f));
            _stage.Caption.ShowMessage(meaning, Milk);
            _recorder.MarkCue(fullness > 0.9f ? "firm" : fullness > 0.1f ? "springy" : "limp");
            GameObject sample = _stage.CreateFoodSample(_stage.FindFood(foodName), size: 0.12f);
            Transform upperTeeth = CreateTeeth();
            Transform lowerTeeth = CreateTeeth();
            Transform view = _stage.Camera.transform;
            upperTeeth.rotation = lowerTeeth.rotation = view.rotation;
            yield return Tween(beats, value =>
            {
                sample.transform.position = view.TransformPoint(new Vector3(0.09f, 0f, 0.38f));
                sample.transform.rotation = view.rotation * Quaternion.Euler(-25f, 30f * Mathf.Sin(value * Mathf.PI * 2f), 12f);

                // 2 回噛みます。硬いと止まり、弾むと戻り、柔らかいとつぶれます。
                float chew = Mathf.Pow(Mathf.Sin(value * Mathf.PI * 2f), 2f);
                float softness = fullness > 0.9f ? 0.02f : fullness > 0.1f ? 0.5f : 0.75f;
                float rebound = fullness > 0.1f && fullness < 0.9f ? 0.18f * Mathf.Sin(value * 45f) * (1f - chew) : 0f;
                _stage.Fork.Squeeze = chew * softness + rebound;
                float knock = fullness > 0.9f ? 0.004f * Mathf.Abs(Mathf.Sin(value * 60f)) * chew : 0f;
                Vector3 bite = view.up * (_stage.Fork.BulbHalfHeight + ToothHalfHeight + knock + 0.022f * (1f - chew));
                Vector3 front = _stage.Fork.BulbPosition - view.forward * 0.03f;
                upperTeeth.position = front + bite;
                lowerTeeth.position = front - bite;
            });
            _stage.Fork.Squeeze = 0f;
            Destroy(upperTeeth.gameObject);
            Destroy(lowerTeeth.gameObject);
            Destroy(sample);
        }

        // 1 本だけでは指に見えるので、前歯を 3 本並べます。
        private Transform CreateTeeth()
        {
            // 口の歯の材質は、唇の外では描かれません。
            var enamel = new Material(Shader.Find("Universal Render Pipeline/Lit")) { color = new Color(0.86f, 0.97f, 1f) };
            enamel.EnableKeyword("_EMISSION");
            enamel.SetColor("_EmissionColor", new Color(0.3f, 0.3f, 0.27f));
            var row = new GameObject("Teeth").transform;
            for (int i = -1; i <= 1; i++)
            {
                GameObject tooth = GameObject.CreatePrimitive(PrimitiveType.Capsule);
                Destroy(tooth.GetComponent<Collider>());
                tooth.GetComponent<Renderer>().sharedMaterial = enamel;
                tooth.transform.SetParent(row, worldPositionStays: false);
                tooth.transform.localPosition = new Vector3(i * 0.023f, 0f, 0f);
                tooth.transform.localScale = new Vector3(0.024f, ToothHalfHeight, 0.02f);
            }

            return row;
        }

        private void Spit(GameObject food, Vector3 target)
        {
            GameObject spawned = _stage.SpitFoodAt(food, target);
            _recorder.MarkCue("spit");
            if (spawned != null && spawned.TryGetComponent(out Food.FoodFlight flight))
            {
                flight.Landed += FoodFlight_Landed;
            }
        }

        private IEnumerator Bite()
        {
            yield return OpenMouth(BiteSeconds / SecondsPerBeat, amount: 0f);
            _recorder.MarkCue("bite");
            _stage.ShakeView(1f);
            _stage.Headline.ClearMessage();
        }

        private IEnumerator OpenMouth(float beats, float amount)
        {
            float from = _stage.Mouth.Open;
            return Tween(beats, value => _stage.Mouth.Open = Mathf.Lerp(from, amount, Mathf.SmoothStep(0f, 1f, value)));
        }

        private IEnumerator MoveOutsideCamera(Vector3 from, Vector3 to, Vector3 target, float fieldOfView, float beats)
        {
            _stage.LookFromOutside(from, target, fieldOfView);
            return Tween(beats, value => _stage.LookFromOutside(Vector3.Lerp(from, to, value), target, fieldOfView));
        }

        // 0 度が手前で、正の向きに回ると左へ進みます。
        private IEnumerator OrbitInsideMouth(float fromDegrees, float toDegrees, float distance, float beats)
        {
            return Tween(beats, value =>
            {
                float degrees = Mathf.Lerp(fromDegrees, toDegrees, Mathf.SmoothStep(0f, 1f, value));
                Vector3 around = Quaternion.Euler(0f, degrees, 0f) * Vector3.back;
                _stage.LookFromInsideMouth(
                    around * distance + Vector3.up * (distance * 0.59f), around * 0.25f + Vector3.up * 0.1f);
            });
        }

        private static IEnumerator FollowMouth(
            Transform follower,
            Transform mouth,
            Func<float, Vector3> getLocalPosition,
            Quaternion localRotation,
            float beats)
        {
            return Tween(beats, value =>
            {
                follower.SetPositionAndRotation(
                    mouth.TransformPoint(getLocalPosition(Mathf.SmoothStep(0f, 1f, value))), mouth.rotation * localRotation);
            });
        }

        private static IEnumerator Tween(float beats, Action<float> applyValue)
        {
            float elapsed = 0f;
            float seconds = beats * SecondsPerBeat;
            while (elapsed < seconds)
            {
                applyValue(elapsed / seconds);
                yield return null;
                elapsed += Time.deltaTime;
            }

            applyValue(1f);
        }

        private IEnumerator WaitUntilBeat(float beat)
        {
            while (Beat < beat - 1e-3f)
            {
                yield return null;
            }
        }

        // スローモーションの間も、映像の長さを拍で決められるようにします。
        private static IEnumerator WaitForRealBeats(float beats)
        {
            float remaining = beats * SecondsPerBeat;
            while (remaining > 1e-3f)
            {
                yield return null;
                remaining -= Time.deltaTime / Time.timeScale;
            }
        }

        private void ShowBetweenTeeth(string message, Color color)
        {
            _stage.Headline.Layer = TextLayer.BehindTeeth;
            _stage.PlaceText(_stage.Headline, Middle, BetweenTeeth);
            _stage.Headline.ShowMessage(message, color);
            _recorder.MarkCue("text");
        }

        private void ShowMiddle(string message, Color color)
        {
            _stage.Headline.Layer = TextLayer.InFront;
            _stage.PlaceText(_stage.Headline, Middle, new Vector2(0.84f, 0.32f));
            _stage.Headline.ShowMessage(message, color);
            _recorder.MarkCue("text");
        }

        private void ShowBelow(string message, Color color)
        {
            _stage.Headline.Layer = TextLayer.BehindTeeth;
            _stage.PlaceText(_stage.Headline, new Vector2(0.5f, 0.18f), new Vector2(0.84f, 0.16f));
            _stage.Headline.ShowMessage(message, color);
            _recorder.MarkCue("text");
        }

        private void ShowAbove(string message, Color color)
        {
            _stage.Headline.Layer = TextLayer.InFront;
            _stage.PlaceText(_stage.Headline, new Vector2(0.5f, 0.87f), new Vector2(0.92f, 0.2f));
            _stage.Headline.ShowMessage(message, color);
            _recorder.MarkCue("text");
        }

        private void LookAtFieldFromMouth(string field, float distance, float height)
        {
            Vector3 center = GetFieldCenter(field);
            _stage.LookFromInsideMouth(
                center.normalized * distance + Vector3.up * height, center * 0.95f + Vector3.up * 0.1f);
        }

        // 顔が見えるように、村人のなるべく正面から眺めます。
        private void LookFromMouthAtFace(VillagerMood villager, float distance, float height)
        {
            Vector3 face = villager.transform.position + Vector3.up * 0.09f;
            Vector3 direction = _stage.GetClearViewDirection(villager, distance);
            _stage.LookFromInsideMouth(face + direction * distance + Vector3.up * height, face);
        }

        // 受け取った村人の喜ぶ顔を、口の外から大きく見せます。
        private void LookAtHappyFace(VillagerMood villager)
        {
            HideMouth();
            Vector3 face = villager.transform.position + Vector3.up * 0.07f;
            Vector3 direction = _stage.GetClearViewDirection(villager, distance: 0.36f);
            _stage.LookFromOutside(face + direction * 0.36f + Vector3.up * 0.09f, face + Vector3.up * 0.01f, 34f);
        }

        private void LookAtFloatingMouth(string field, float mouthOpen)
        {
            Vector3 center = GetFieldCenter(field);
            Vector3 away = center.normalized;
            _stage.Mouth.Open = mouthOpen;
            _stage.PlaceMouth(away * -0.05f + Vector3.up * 0.52f, center * 2f + Vector3.up * 0.24f, scale: 0.52f);
            _stage.LookFromOutside(away * 1.6f + Vector3.up * 0.62f, Vector3.up * 0.5f, 38f);
        }

        private static Vector3 GetFieldCenter(string field)
        {
            float x = field == Village || field == Mountain ? -0.31f : 0.31f;
            float z = field == Village || field == Sea ? -0.31f : 0.31f;
            return new Vector3(x, 0f, z);
        }

        private void FoodFlight_Landed()
        {
            _recorder.MarkCue("land");
        }
    }
}
