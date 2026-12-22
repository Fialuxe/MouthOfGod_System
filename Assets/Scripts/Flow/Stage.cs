using System;
using System.Collections.Generic;
using MouthOfGod.Tutorial;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// 体験の舞台 1 つです。チュートリアルの部屋と、本編のミニチュアの 2 つがあります。
    /// </summary>
    /// <remarks>
    /// <para>
    /// シーンに 1 つずつ置きます。体験者のリグ・巫女・雲は、Main シーンに 1 組だけあり、どちらの舞台でも同じ物を使います。
    /// </para>
    /// <para>
    /// 2 つのシーンは、同時に開いたままにします。見せる舞台だけを <see cref="Enter"/> で出し、もう一方は <see cref="Leave"/> で隠します。
    /// 同じ ID のフィールドが両方のシーンにあるので、2 つの舞台を同時に出さないでください。
    /// </para>
    /// </remarks>
    [DefaultExecutionOrder(-1000)] // フィールドが登録される前に、隠しておくためです。
    public sealed class Stage : MonoBehaviour
    {
        public enum StageKind { Tutorial, Main }

        [Tooltip("この舞台の種類です。Tutorial が終わると、Main へ進みます。")]
        [SerializeField] StageKind kind = StageKind.Main;

        [Tooltip("この舞台のときだけ出す物です。明かりと Volume も入れます。体験者のリグ・巫女・雲・AprilTag の部品は、入れません。")]
        [SerializeField] GameObject[] shown = new GameObject[0];

        [Tooltip("この舞台のときだけ効かせる当たり判定です。位置合わせの部品が付いていて、物ごとは隠せないときに使います。")]
        [SerializeField] Collider[] colliders = new Collider[0];

        [Tooltip("体験の最後に見せる、終わりの合図です。チュートリアルの部屋だけに入れます。")]
        [SerializeField] Farewell farewell;

        [Tooltip("この舞台の最後の場面が終わったときに開く戸です。空なら、すぐ次の舞台へ移ります。")]
        [SerializeField] SlidingDoors exitDoors;

        /// <summary>舞台を出した直後に出ます。</summary>
        public event Action Entered;

        /// <summary>場面が始まる直前に出ます。</summary>
        public event Action<Chapter> ChapterStarted;

        /// <summary>場面が終わったときに出ます。飛ばされたときは、2 つ目の値が <see langword="false"/> です。</summary>
        public event Action<Chapter, bool> ChapterFinished;

        public StageKind Kind => kind;

        /// <summary>体験の最後に見せる、終わりの合図です。無ければ <see langword="null"/> です。</summary>
        public Farewell Farewell => farewell;

        /// <summary>この舞台の場面を、並び順に返します。無効な場面は入りません。</summary>
        public IEnumerable<Chapter> Chapters
        {
            get
            {
                foreach (Transform child in transform)
                    if (child.gameObject.activeInHierarchy && child.TryGetComponent(out Chapter chapter)) yield return chapter;
            }
        }

        void Awake()
        {
            // 隠すと Animator が最初の状態に戻り、困っている村人が立ち上がってしまうので、状態を残します。
            foreach (GameObject item in shown)
                if (item != null)
                    foreach (Animator animator in item.GetComponentsInChildren<Animator>(true)) animator.keepAnimatorStateOnDisable = true;
            Leave();
        }

        /// <summary>この舞台の物を出し、空と環境光をこのシーンの設定に切り替えます。</summary>
        public void Enter()
        {
            SceneManager.SetActiveScene(gameObject.scene);
            SetShown(true);
            DynamicGI.UpdateEnvironment(); // 加算ロードしたシーンの空から、環境光を作り直します。
            Entered?.Invoke();
        }

        /// <summary>この舞台の物を隠します。</summary>
        public void Leave() => SetShown(false);

        /// <summary>出口の戸を開け、開ききるまで待ちます。戸が無ければ、すぐ戻ります。</summary>
        public async Awaitable OpenExit(System.Threading.CancellationToken token)
        {
            if (exitDoors != null) await exitDoors.Open(token);
        }

        internal void NotifyStarted(Chapter chapter) => ChapterStarted?.Invoke(chapter);

        internal void NotifyFinished(Chapter chapter, bool completed) => ChapterFinished?.Invoke(chapter, completed);

        /// <summary>開いているシーンから、指定した種類の舞台を探します。無ければ <see langword="null"/> です。</summary>
        public static Stage Find(StageKind kind)
        {
            foreach (Stage stage in FindObjectsByType<Stage>(FindObjectsSortMode.None))
                if (stage.kind == kind) return stage;
            return null;
        }

        void SetShown(bool on)
        {
            foreach (GameObject item in shown) if (item != null) item.SetActive(on);
            foreach (Collider item in colliders) if (item != null) item.enabled = on;
        }
    }
}
