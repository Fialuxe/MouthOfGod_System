using System;
using System.Collections.Generic;
using System.Threading;
using MouthOfGod.Tutorial;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// 体験の進行役です。舞台（<see cref="Stage"/>）ごとに、並べた場面（<see cref="Chapter"/>）を上から順に流します。
    /// </summary>
    /// <remarks>
    /// <para>
    /// Main シーンに 1 つ置きます。
    /// スタッフは、今の場面を飛ばすこと、最初からやり直すこと、チュートリアルと本編を行き来することができます。
    /// </para>
    /// <para>
    /// チュートリアルのシーンから Play すると、チュートリアルから本編へ続けて流します。
    /// Main シーンから Play すると、本編だけを流します。
    /// どちらも、最後はチュートリアルの部屋へ戻り、終わりの合図（<see cref="Farewell"/>）を出し続けます。
    /// 合図のあと、ヘッドセットが外され、次の人がかぶると、最初からやり直します。
    /// </para>
    /// <para>
    /// 無効な子と、<see cref="Chapter"/> が付いていない子は飛ばします。
    /// 1 つの場面が例外で壊れても、体験は止めずに次の場面へ進みます。
    /// </para>
    /// </remarks>
    public sealed class TutorialHandler : MonoBehaviour
    {
        // 部屋が開けず、設定を読めないときに使います。
        const float FallbackNextGuestSeconds = 30f;

        [Tooltip("今の場面を飛ばす操作です。左の X の 1 秒長押し（シナリオブックの決まり）と、開発用の N キーです。空のままなら、この 2 つを自動で割り当てます。")]
        [SerializeField] InputAction skip = new InputAction("Skip", InputActionType.Button);

        [Tooltip("最初からやり直す操作です。左のメニューボタンの 2 秒長押しと、開発用の Backspace キーです。空のままなら、この 2 つを自動で割り当てます。")]
        [SerializeField] InputAction restart = new InputAction("Restart", InputActionType.Button);

        [Tooltip("チュートリアルと本編を行き来する操作です。左の Y の 1 秒長押しと、開発用の T キーです。空のままなら、この 2 つを自動で割り当てます。")]
        [SerializeField] InputAction switchStage = new InputAction("SwitchStage", InputActionType.Button);

        [Tooltip("チュートリアルのシーンの名前です。Build Settings に登録してあるシーンにします。Main から始めたときは、行き来する操作で初めて読み込みます。")]
        [SerializeField] string tutorialScene = "Tutorial";

        [Tooltip("導入の動画・部屋・本編が入れ替わる間、体験者を包む霞です。空なら、すぐ切り替わります。")]
        [SerializeField] MistCurtain curtain;

        Stage _stage; // いま出している舞台です。
        bool _roomIsOnlyForFarewell; // Main から始めて、終わりの合図のためだけに部屋を開いたときです。
        GuestChange _guests; // 次の体験者を待っている間だけあります。

        CancellationTokenSource _run;     // 体験全体です。やり直すと取り消します。
        CancellationTokenSource _chapter; // 今の場面です。飛ばすと取り消します。

        /// <summary>今の場面の待ちに使う取り消しの合図です。<see cref="Wait"/> が使います。</summary>
        internal static CancellationToken Token { get; private set; }

        /// <summary>場面の中で使う霞です。無ければ <see langword="null"/> です。</summary>
        internal static MistCurtain Curtain { get; private set; }

        /// <summary>場面をまたいで覚えておくことです。最初からやり直すと消えます。</summary>
        internal static HashSet<string> Memory { get; } = new HashSet<string>();

        /// <summary>今の場面の名前です。場面を流していないときは空文字です。</summary>
        public string Current { get; private set; } = "";

        void Awake()
        {
            if (skip.bindings.Count == 0)
            {
                skip.AddBinding("<XRController>{LeftHand}/primaryButton").WithInteraction("hold(duration=1)");
                skip.AddBinding("<Keyboard>/n");
            }
            if (restart.bindings.Count == 0)
            {
                restart.AddBinding("<XRController>{LeftHand}/menuButton").WithInteraction("hold(duration=2)");
                restart.AddBinding("<Keyboard>/backspace");
            }
            if (switchStage.bindings.Count == 0)
            {
                switchStage.AddBinding("<XRController>{LeftHand}/secondaryButton").WithInteraction("hold(duration=1)");
                switchStage.AddBinding("<Keyboard>/t");
            }
            Curtain = curtain;
            if (curtain != null) curtain.CloseNow();
            switchStage.performed += _ => SwitchStage();
            skip.performed += _ => Skip();
            restart.performed += _ => Restart();
        }

        void OnEnable()
        {
            skip.Enable();
            restart.Enable();
            switchStage.Enable();
        }

        void OnDisable()
        {
            skip.Disable();
            restart.Disable();
            switchStage.Disable();
            _run?.Cancel();
        }

        void Start() => Restart();

        /// <summary>今の場面を飛ばして、次の場面へ進みます。</summary>
        public void Skip() => _chapter?.Cancel();

        /// <summary>覚えたことを消し、最初の場面からやり直します。</summary>
        /// <remarks>
        /// チュートリアルのシーンが開いていれば、チュートリアルから始めます。開いていなければ、本編から始めます。
        /// Play を始めたときも、これで最初の場面を流します。
        /// </remarks>
        [ContextMenu("Restart")]
        public void Restart()
            => Begin(Stage.Find(Stage.StageKind.Tutorial) != null && !_roomIsOnlyForFarewell ? Stage.StageKind.Tutorial : Stage.StageKind.Main);

        /// <summary>チュートリアルにいれば本編へ、本編にいればチュートリアルへ移り、その最初の場面から流します。</summary>
        [ContextMenu("Switch Tutorial / Main")]
        public void SwitchStage()
        {
            bool isInTutorial = _stage != null && _stage.Kind == Stage.StageKind.Tutorial;
            if (!isInTutorial) _roomIsOnlyForFarewell = false; // 部屋へ自分で移ったら、やり直しも部屋から始めます。
            Begin(isInTutorial ? Stage.StageKind.Main : Stage.StageKind.Tutorial);
        }

        // 流れている場面を取り消し、巫女の声と残っていた食べ物を消してから、first の舞台を始めます。
        void Begin(Stage.StageKind first)
        {
            _run?.Cancel();
            _guests = null;
            _run = CancellationTokenSource.CreateLinkedTokenSource(destroyCancellationToken);
            Memory.Clear();
            Current = ""; // 前の場面の名前が、次の場面が始まるまで残らないようにします。
            foreach (Stage stage in FindObjectsByType<Stage>(FindObjectsSortMode.None))
                foreach (Chapter chapter in stage.GetComponentsInChildren<Chapter>(true)) chapter.OnRestart();
            Miko.Hush();
            Foods.Clear();
            Foods.ClearOverrides();
            _ = RunAll(first, _run.Token);
        }

        // first の舞台から、本編の終わりまで流します。run が取り消されたら、途中で抜けます。
        async Awaitable RunAll(Stage.StageKind first, CancellationToken run)
        {
            try
            {
                // ほかの部品の Start が済むよう、1 フレーム待ちます。
                await Awaitable.NextFrameAsync(run);
                if (first == Stage.StageKind.Tutorial)
                {
                    Stage tutorial = await FindOrLoadTutorial(run);
                    if (tutorial != null)
                    {
                        await Enter(tutorial, run);
                        await RunChapters(tutorial, run);
                        await tutorial.OpenExit(run);
                    }
                }
                Stage main = Stage.Find(Stage.StageKind.Main);
                await Enter(main, run);
                await RunChapters(main, run);
                await ShowFarewell(run);
                Debug.Log("[Flow] すべての場面が終わりました。次の体験者を待ちます。");
            }
            catch (OperationCanceledException) { } // やり直しです。新しい RunAll が始まっています。
            catch (Exception e) { Debug.LogException(e); }
        }

        // 霞に包まれて部屋へ戻り、終わりの合図を出します。合図は、次に舞台を出すまで残ります。
        async Awaitable ShowFarewell(CancellationToken run)
        {
            WatchForNextGuest();
            Token = run; // 場面の外なので、飛ばす操作では消えません。
            Current = nameof(Farewell);
            if (curtain != null) await curtain.Close(run);
            if (Stage.Find(Stage.StageKind.Tutorial) == null) _roomIsOnlyForFarewell = true;
            Stage room = await FindOrLoadTutorial(run);
            if (room == null || room.Farewell == null)
            {
                Debug.LogError("[Flow] 終わりの合図（Stage の Farewell）がないので、巫女の言葉だけで終わります。", this);
                if (curtain != null) await curtain.Open(run);
                await Miko.Say(Farewell.Line);
                return;
            }
            await SwapStage(room, run);
            Clouds.SetShown(false);
            room.Farewell.PrepareRoom(Camera.main != null ? Camera.main.transform : null);
            if (curtain != null) await curtain.Open(run);
            await room.Farewell.Show(run);
        }

        // 体験者がヘッドセットを外し、決めた秒数より後に次の人がかぶったら、最初からやり直します。
        // ヘッドセットがないとき（PC だけのとき）は、何も起きません。やり直す操作で進みます。
        void Update()
        {
            if (_guests == null) return;
            GuestChange.Step step = _guests.Observe(Headset.IsWorn, DateTime.UtcNow);
            // 次の人がかぶった瞬間に、前の人の終わりの合図が見えないようにします。
            if (step != GuestChange.Step.SameGuest && curtain != null) curtain.CloseNow();
            if (step == GuestChange.Step.NextGuestArrived) Restart();
        }

        // 結果が出た所で外す人もいるので、終わりの合図を待たずに見張り始めます。
        void WatchForNextGuest()
        {
            Stage room = Stage.Find(Stage.StageKind.Tutorial);
            _guests ??= new GuestChange(room != null && room.Farewell != null ? room.Farewell.NextGuestSeconds : FallbackNextGuestSeconds);
        }

        // Quest 単体では、外すとアプリごと止まり、外している間は毎フレームの確認ができません。
        void OnApplicationPause(bool isPaused)
        {
            if (isPaused) _guests?.Observe(false, DateTime.UtcNow);
        }

        async Awaitable<Stage> FindOrLoadTutorial(CancellationToken run)
        {
            Stage tutorial = Stage.Find(Stage.StageKind.Tutorial);
            if (tutorial != null) return tutorial;
            if (!Application.CanStreamedLevelBeLoaded(tutorialScene))
            {
                Debug.LogError($"[Flow] シーン「{tutorialScene}」が Build Settings にないので、開けません。", this);
                return null;
            }
            // 読み込みの途中でやり直されたときに、同じシーンを 2 つ開かないようにします。
            if (!SceneManager.GetSceneByName(tutorialScene).IsValid()) SceneManager.LoadSceneAsync(tutorialScene, LoadSceneMode.Additive);
            while ((tutorial = Stage.Find(Stage.StageKind.Tutorial)) == null) await Awaitable.NextFrameAsync(run);
            return tutorial;
        }

        // 霞で包んでいる間に、舞台を入れ替えます。最初の場面が動画なら、霞を晴らすのは動画に任せます。
        async Awaitable Enter(Stage next, CancellationToken run)
        {
            if (curtain != null) await curtain.Close(run);
            await SwapStage(next, run);
            Clouds.SetShown(true);
            if (curtain != null && !FirstChapterOpensCurtain(next)) await curtain.Open(run);
        }

        // 舞台を入れ替えます。もう出ている舞台なら、中の物を最初に戻すだけです。
        async Awaitable SwapStage(Stage next, CancellationToken run)
        {
            if (_stage != next && _stage != null)
            {
                Foods.Clear();
                foreach (Chapter chapter in _stage.GetComponentsInChildren<Chapter>(true)) chapter.OnRestart(); // 点数の表示など、前の舞台に残した物を消します。
                _stage.Leave();
            }
            _stage = next;
            next.Enter();
            await Awaitable.NextFrameAsync(run);
            foreach (Field field in Field.All) field.Restart();
        }

        static bool FirstChapterOpensCurtain(Stage stage)
        {
            foreach (Chapter chapter in stage.Chapters) return chapter.OpensCurtainItself;
            return false;
        }

        // 舞台の場面を、上から順に流します。
        async Awaitable RunChapters(Stage stage, CancellationToken run)
        {
            foreach (Chapter chapter in stage.Chapters)
            {
                run.ThrowIfCancellationRequested();
                var chapterRun = CancellationTokenSource.CreateLinkedTokenSource(run);
                _chapter = chapterRun;
                Token = chapterRun.Token;
                Current = chapter.name;
                Debug.Log("[Flow] 場面: " + Current);
                stage.NotifyStarted(chapter);
                if (chapter is Ending) WatchForNextGuest();
                bool completed = false;
                try
                {
                    await chapter.Play();
                    completed = true;
                }
                catch (OperationCanceledException) when (!run.IsCancellationRequested) { Debug.Log("[Flow] 飛ばしました: " + Current); }
                catch (Exception e) when (e is not OperationCanceledException) { Debug.LogException(e); } // 1 つの場面が壊れても、体験は止めずに次へ進みます。
                finally
                {
                    // やり直したあとは、新しい RunAll の場面を消さないように、自分の分だけ片付けます。
                    if (_chapter == chapterRun)
                    {
                        Miko.Hush();
                        Foods.DropHeld();
                        _chapter = null;
                    }
                    chapterRun.Dispose();
                }
                stage.NotifyFinished(chapter, completed);
                if (curtain != null && curtain.IsCovering) await curtain.Open(run); // 霞の途中で飛ばされたときに、包まれたままにしません。
            }
        }
    }
}
