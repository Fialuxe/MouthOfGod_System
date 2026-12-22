using System.Threading;
using MouthOfGod.Tutorial;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// 体験の終わりの合図です。始まりの部屋の障子を閉め、ヘッドセットを外す案内の掛け軸を下ろします。
    /// </summary>
    /// <remarks>
    /// <para>
    /// チュートリアルの <see cref="Stage"/> と同じ物に付けます。
    /// 掛け軸は、次に舞台が出るまで下がったままです。聞き逃しても、見れば終わりだと分かるようにするためです。
    /// </para>
    /// <para>
    /// 本編が終わったとき、体験者は台の周りのどこにいて、どちらを向いているか分かりません。
    /// 霞の中で部屋のほうを回し、障子を体験者の正面に置きます。
    /// </para>
    /// </remarks>
    [RequireComponent(typeof(Stage))]
    public sealed class Farewell : MonoBehaviour
    {
        /// <summary>巫女が言う文です。</summary>
        internal const string Line = "You may take off the headset now.";

        const float RolledUpScale = 0.03f;

        [Header("終わり方")]
        [Tooltip("障子が閉まってから、掛け軸が下りきるまでの秒数です。")]
        [SerializeField, Min(0.01f)] float unrollSeconds = 1.2f;

        [Tooltip("ヘッドセットを外してから、次の人に替わったとみなすまでの秒数です。このあと次の人がかぶると、最初から始まります。短くすると、かぶり直しただけで最初に戻ります。")]
        [SerializeField, Min(1f)] float nextGuestSeconds = 30f;

        [Tooltip("体験者から障子までの、いちばん短い距離です。単位はメートルです。短くすると、掛け軸が近すぎて読みにくくなります。")]
        [SerializeField, Min(0f)] float nearestDoorsMeters = 2.8f;

        [Header("声（空なら字幕だけ）")]
        [Tooltip("「You may take off the headset now.」の声です。")]
        [SerializeField] AudioClip byeVoice;

        [Header("つなぎ")]
        [Tooltip("体験者の正面へ回す部屋です。")]
        [SerializeField] Transform room;

        [Tooltip("部屋を回す中心です。本編のミニチュアと同じ所にある台を入れます。")]
        [SerializeField] Transform altar;

        [Tooltip("閉める障子です。")]
        [SerializeField] SlidingDoors doors;

        [Tooltip("終わりの掛け軸です。上の端を原点にします。ふだんは隠しておきます。")]
        [SerializeField] Transform scroll;

        [Tooltip("掛け軸の中の文字と絵です。下りきってから現れます。")]
        [SerializeField] CanvasGroup contents;

        [Tooltip("巫女が案内を言う場所です。掛け軸の文字に重ならない、横に置きます。空なら、体験者のそばで言います。")]
        [SerializeField] Transform mikoSpot;

        Vector3 _homePosition;
        Quaternion _homeRotation;
        Vector3 _scrollScale;

        /// <summary>外してから、次の人に替わったとみなすまでの秒数です。</summary>
        public float NextGuestSeconds => nextGuestSeconds;

        void Awake()
        {
            _homePosition = room.position;
            _homeRotation = room.rotation;
            _scrollScale = scroll.localScale;
            GetComponent<Stage>().Entered += PutRoomBack;
        }

        /// <summary>霞の中で、部屋を体験者の正面へ回し、障子を開けておきます。舞台を出したあとに呼びます。</summary>
        /// <param name="head">体験者の頭です。<see langword="null"/> なら、部屋を回しません。</param>
        public void PrepareRoom(Transform head)
        {
            GetComponent<TutorialRoom>().HideSigns();
            doors.OpenNow();
            if (head != null) TurnDoorsTo(head);
        }

        /// <summary>障子を閉め、掛け軸を下ろし、巫女が言い終わるまで待ちます。掛け軸は残ります。</summary>
        public async Awaitable Show(CancellationToken token)
        {
            // 体験者のそばにいたままだと、巫女が掛け軸の文字を隠します。
            if (mikoSpot != null) Miko.Stay();
            Awaitable mikoArrival = Miko.GoTo(mikoSpot);
            await doors.Close(token);
            await mikoArrival;
            token.ThrowIfCancellationRequested();
            contents.alpha = 0f;
            scroll.gameObject.SetActive(true);
            for (float time = 0f; time < unrollSeconds; time += Time.deltaTime)
            {
                float unrolled = Mathf.SmoothStep(0f, 1f, time / unrollSeconds);
                scroll.localScale = Vector3.Scale(_scrollScale, new Vector3(1f, Mathf.Lerp(RolledUpScale, 1f, unrolled), 1f));
                contents.alpha = Mathf.InverseLerp(0.6f, 1f, unrolled);
                await Awaitable.NextFrameAsync(token);
            }
            scroll.localScale = _scrollScale;
            contents.alpha = 1f;
            await Miko.Say(Line, byeVoice, pointAt: scroll);
        }

        void PutRoomBack()
        {
            // 掛け軸の横にとどまったままだと、次の体験者から遠すぎます。
            if (scroll.gameObject.activeSelf) Miko.Follow();
            scroll.gameObject.SetActive(false);
            room.SetPositionAndRotation(_homePosition, _homeRotation);
        }

        void TurnDoorsTo(Transform head)
        {
            Vector3 gaze = Vector3.ProjectOnPlane(head.forward, Vector3.up);
            // 真下を向いているときは、頭の上の向きが正面です。
            if (gaze.sqrMagnitude < 0.01f) gaze = Vector3.ProjectOnPlane(head.up, Vector3.up);
            gaze.Normalize();

            Vector3 toDoors = Vector3.ProjectOnPlane(doors.transform.position - altar.position, Vector3.up);
            Vector3 center = altar.position;
            Quaternion turn = Quaternion.FromToRotation(toDoors.normalized, gaze);
            // 正反対を向くと、FromToRotation の軸が決まらず、部屋が逆さになることがあります。
            if (Vector3.Dot(toDoors.normalized, gaze) < -0.999f) turn = Quaternion.AngleAxis(180f, Vector3.up);

            float distance = Vector3.Dot(center + gaze * toDoors.magnitude - head.position, gaze);
            Vector3 pushAway = gaze * Mathf.Max(0f, nearestDoorsMeters - distance);
            room.SetPositionAndRotation(center + turn * (room.position - center) + pushAway, turn * room.rotation);
        }
    }
}
