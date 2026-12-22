using System;
using MouthOfGod.Tutorial;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// チュートリアルの部屋を、いまの場面に合わせます。掛け軸の印と、台に出す物を切り替えます。
    /// </summary>
    /// <remarks>
    /// <see cref="Stage"/> と同じ物に付けます。
    /// 場面を飛ばしても、やり直しても、いまの場面だけを見て決め直すので、前の場面の物は残りません。
    /// </remarks>
    [RequireComponent(typeof(Stage))]
    public sealed class TutorialRoom : MonoBehaviour
    {
        [Serializable]
        struct Step
        {
            [Tooltip("この段の場面です。")]
            public Chapter chapter;

            [Tooltip("この段を説明する掛け軸です。")]
            public StepScroll scroll;
        }

        [Serializable]
        struct Blessing
        {
            [Tooltip("食感の ID です。例: placeholder-a")]
            public string texture;

            [Tooltip("この食感で決定したときに生まれる食べ物の Prefab です。")]
            public GameObject food;
        }

        [Header("撮影で触る所")]
        [Tooltip("オフにすると、掛け軸と額を隠します。文字のない部屋を撮るときに使います。")]
        [SerializeField] bool showSteps = true;

        [Tooltip("フィールドが台からせり上がる秒数です。0 なら、すぐ出ます。")]
        [SerializeField, Min(0f)] float riseSeconds = 1.6f;

        [Tooltip("フィールドがせり上がり始める深さです。単位はメートルです。")]
        [SerializeField, Min(0f)] float riseDepth = 0.32f;

        [Header("つなぎ")]
        [Tooltip("教える順に並べます。")]
        [SerializeField] Step[] steps = new Step[0];

        [Tooltip("掛け軸のほかに、Show Steps で隠す物です。")]
        [SerializeField] GameObject[] signs = new GameObject[0];

        [Tooltip("この場面から、台にフィールドを出します。それまでは台のふたを閉じておき、操作だけに集中してもらいます。")]
        [SerializeField] Chapter fieldsFrom;

        [Tooltip("台にフィールドを出すまでの間、食感ごとに生まれる食べ物です。フィールドがないと何も生まれず、決定しても反応がないので、ここで決めておきます。")]
        [SerializeField] Blessing[] blessings = new Blessing[0];

        [Tooltip("台にせり上がるフィールドです。")]
        [SerializeField] Transform fields;

        [Tooltip("フィールドを出すまで、台に閉じておくふたです。")]
        [SerializeField] GameObject lid;

        [Tooltip("やり直すときに閉じる戸です。")]
        [SerializeField] SlidingDoors doors;

        Stage _stage;
        Vector3 _fieldsHome;
        float _risen = 1f;

        void Awake()
        {
            _stage = GetComponent<Stage>();
            _fieldsHome = fields.localPosition;
            _stage.Entered += Clear;
            _stage.ChapterStarted += Show;
            _stage.ChapterFinished += Finish;
        }

        void OnValidate() => ShowSigns();

        void Update()
        {
            if (_risen >= 1f) return;
            _risen = riseSeconds > 0f ? Mathf.Min(1f, _risen + Time.deltaTime / riseSeconds) : 1f;
            float down = (1f - Mathf.SmoothStep(0f, 1f, _risen)) * riseDepth;
            fields.localPosition = _fieldsHome + Vector3.down * down;
        }

        // 部屋を、だれもまだ何もしていない状態に戻します。
        void Clear()
        {
            doors.CloseNow();
            foreach (Step step in steps) step.scroll.Set(StepScroll.Look.Waiting);
            ShowFields(false);
            ShowSigns();
        }

        void Show(Chapter chapter)
        {
            int now = Array.FindIndex(steps, s => s.chapter == chapter);
            for (int i = 0; i < steps.Length; i++)
                if (i == now) steps[i].scroll.Set(StepScroll.Look.Now);
                else if (i > now) steps[i].scroll.Set(StepScroll.Look.Waiting);
            bool withFields = now >= 0 && now >= Array.FindIndex(steps, s => s.chapter == fieldsFrom);
            ShowFields(withFields);

            // 場面が自分で決める食べ物（りんごなど）は、このあと場面の中で上書きされます。
            Foods.ClearOverrides();
            if (withFields) return;
            foreach (Blessing blessing in blessings) Foods.Override(blessing.texture, blessing.food);
        }

        void Finish(Chapter chapter, bool completed)
        {
            int index = Array.FindIndex(steps, s => s.chapter == chapter);
            if (index >= 0) steps[index].scroll.Set(completed ? StepScroll.Look.Done : StepScroll.Look.Waiting);
        }

        void ShowFields(bool on)
        {
            lid.SetActive(!on);
            if (fields.gameObject.activeSelf == on) return;
            Foods.Clear(); // ふたの上に残った食べ物が、出てきたフィールドに届いたことにならないようにします。
            fields.gameObject.SetActive(on);
            if (!on) return;
            foreach (Field field in Field.All) field.Restart();
            _risen = 0f;
            fields.localPosition = _fieldsHome + Vector3.down * riseDepth;
        }

        /// <summary>教えるための掛け軸と額を隠します。体験の最後に、この部屋へ戻ったときに使います。</summary>
        /// <remarks>次に舞台が出ると、元に戻ります。</remarks>
        public void HideSigns() => SetSigns(false);

        void ShowSigns() => SetSigns(showSteps);

        void SetSigns(bool shown)
        {
            foreach (Step step in steps) if (step.scroll != null) step.scroll.gameObject.SetActive(shown);
            foreach (GameObject sign in signs) if (sign != null) sign.SetActive(shown);
        }
    }
}
