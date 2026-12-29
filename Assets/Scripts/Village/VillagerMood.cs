using UnityEngine;

namespace MouthOfGod.Village
{
    /// <summary>
    /// 村人の気持ちを、Animator と頭の上の印で見せます。
    /// 悩んでいるか元気かは <see cref="FieldStages"/> が決めます。
    /// </summary>
    /// <remarks>
    /// <para>
    /// 悩んでいる間は Worried で、ときどきうなだれます（Slump）。
    /// 間隔は人ごとにばらつかせ、全員が同時に動かないようにします。
    /// 元気なときは Idle で、ステップが済むと Victory を 1 回やって喜びます。
    /// </para>
    /// <para>
    /// 体験者の行動への反応（喜ぶ・倒れる・驚く）は、トリガーを使わず、その場でステートを切り替えて始めます。
    /// トリガーだと、うなだれる・起きるの切り替えが終わるまで待たされ、反応が遅れるためです。
    /// 反応のあとにどこへ戻るかは、Animator Controller が Worried と Collapsed の bool を見て決めます。
    /// </para>
    /// <para>
    /// 頼まれていない物が届くと、<see cref="FieldStages"/> が <see cref="Collapse"/> で倒します。
    /// 倒れる動きのあと Collapsed のステートにとどまり、<see cref="Revive"/> で起き上がります。
    /// Animator Controller に Collapsed の bool が無い村人（動物など）は倒れません。
    /// </para>
    /// <para>
    /// Animator Controller は Assets/Prefabs/Village/Villager.controller です。
    /// 動きを直すときは、そちらを直します。
    /// </para>
    /// </remarks>
    public sealed class VillagerMood : MonoBehaviour
    {
        static readonly int WorriedBool = Animator.StringToHash("Worried");
        static readonly int SlumpBool = Animator.StringToHash("Slump");
        const string CollapsedBoolName = "Collapsed";
        static readonly int CollapsedBool = Animator.StringToHash(CollapsedBoolName);

        static readonly int VictoryState = Animator.StringToHash("Victory");
        static readonly int StartleState = Animator.StringToHash("Startle");
        static readonly int CollapseState = Animator.StringToHash("Collapse");
        static readonly int CollapsedState = Animator.StringToHash("Collapsed");
        const float ReactionBlendSeconds = 0.12f; // 長くすると、反応の始まりが前の動きに埋もれます

        [Tooltip("悩んでいる間だけ見える、頭の上の印です。吹き出しや粒も、この印の位置に出ます。空なら村人の位置を使います。")]
        [SerializeField] GameObject worryMark;

        [Tooltip("体を起こしている時間（秒）の範囲です。X が最短、Y が最長で、この間でばらつきます。")]
        [SerializeField] Vector2 uprightSeconds = new Vector2(4f, 9f);

        [Tooltip("うなだれている時間（秒）の範囲です。X が最短、Y が最長で、この間でばらつきます。")]
        [SerializeField] Vector2 slumpSeconds = new Vector2(3f, 6f);

        Animator _animator;
        bool _applied; // Animator に一度でも反映したか。最初の 1 回だけ、動きの途中から始めます
        bool _worried;
        bool _slumped;
        bool _collapsed;
        float _collapseAt = -1f; // 倒れる動きを始める時刻（Time.time）です。-1 は、待っていません
        float _nextSwitch; // 次に、うなだれる・起きるを切り替える時刻（Time.time）です

        public GameObject WorryMark { get => worryMark; set => worryMark = value; }

        /// <summary>欲しい物を、頭の上の吹き出しで見せます。</summary>
        /// <param name="icon">欲しい物の絵です。<see langword="null"/> なら、<paramref name="label"/> の文字を出します。</param>
        /// <param name="label">絵が無いときに出す文字です。</param>
        /// <remarks>
        /// 同じ物に <see cref="VillagerBubble"/> が無ければ、警告を出して何もしません。
        /// </remarks>
        public void ShowWant(Texture2D icon, string label)
        {
            if (TryGetComponent(out VillagerBubble bubble)) bubble.Show(icon, label);
            else Debug.LogWarning($"[VillagerMood] {name}: 吹き出し（VillagerBubble）が無いので、欲しい物を見せられません。", this);
        }

        /// <summary>欲しい物が終わったことを、吹き出しで見せます。</summary>
        /// <param name="resolved">届いたときは <see langword="true"/>、届かずに終わったときは <see langword="false"/> です。</param>
        public void CloseWant(bool resolved)
        {
            if (TryGetComponent(out VillagerBubble bubble)) bubble.Close(resolved);
        }

        /// <summary>違う物が届いて願いが叶わなかったことを、絵馬が割れる動きで見せます。</summary>
        public void BreakWant()
        {
            if (TryGetComponent(out VillagerBubble bubble))
            {
                bubble.BreakPlaque();
            }
        }

        /// <summary>悩んでいて、倒れていないかを返します。</summary>
        public bool IsWorried => _worried && !_collapsed;

        public bool IsCollapsed => _collapsed;

        /// <summary>倒れる動きを持っているかを返します。</summary>
        /// <value>Animator Controller に Collapsed の bool があれば <see langword="true"/> です。</value>
        public bool CanCollapse
        {
            get
            {
                if (!HasAnimator()) return false;
                foreach (var parameter in _animator.parameters)
                    if (parameter.type == AnimatorControllerParameterType.Bool && parameter.name == CollapsedBoolName) return true;
                return false;
            }
        }

        /// <summary>倒れて、<see cref="Revive"/> まで起き上がらなくなります。</summary>
        /// <param name="delaySeconds">倒れる動きを始めるまでの秒数です。待つ間も、<see cref="IsCollapsed"/> は <see langword="true"/> です。</param>
        /// <returns>倒れたときは <see langword="true"/> を返します。<see cref="CanCollapse"/> でなければ何もせず <see langword="false"/> です。</returns>
        public bool Collapse(float delaySeconds = 0f)
        {
            if (!CanCollapse) return false;
            _collapsed = true;
            // Play 中でないと Update が動かないので、待たずに倒します。
            if (delaySeconds > 0f && Application.isPlaying)
            {
                _collapseAt = Time.time + delaySeconds;
            }
            else
            {
                StartCollapseMotion();
            }
            return true;
        }

        void StartCollapseMotion()
        {
            _collapseAt = -1f;
            if (!HasAnimator()) return;
            if (worryMark != null) worryMark.SetActive(false);
            _animator.SetBool(CollapsedBool, true);
            // 起こされた直後で、まだ床にいるときは、立った姿勢から倒れ直さないようにします。
            if (!IsPlaying(CollapseState) && !IsPlaying(CollapsedState) && StartReaction(CollapseState)) PlayCollapseSound();
        }

        void PlayCollapseSound()
        {
            DeliveryFx fx = DeliveryFx.Of(this);
            if (fx != null && fx.Reactions != null)
            {
                fx.PlaySound(fx.Reactions.CollapseSound, fx.Reactions.CollapseVolume);
            }
        }

        /// <summary>驚いてのけぞり、身をかばいます。終わると、元の動きに戻ります。</summary>
        /// <returns>動きを始めたときは <see langword="true"/> です。倒れているときと、この動きが無い村人では何もしません。</returns>
        public bool Startle() => !_collapsed && HasAnimator() && StartReaction(StartleState);

        /// <summary>倒れていたら起き上がらせます。倒れていなければ何もしません。</summary>
        public void Revive()
        {
            if (!_collapsed) return;
            _collapsed = false;
            _collapseAt = -1f;
            if (worryMark != null) worryMark.SetActive(_worried);
            if (HasAnimator()) _animator.SetBool(CollapsedBool, false);
        }

        /// <summary>悩むか元気かを決めます。</summary>
        /// <param name="worried"><see langword="true"/> なら悩み、<see langword="false"/> なら元気にします。</param>
        /// <param name="celebrate">
        /// <see langword="true"/> なら、元気になった人が喜びます。
        /// 最初に Animator へ反映するときは使いません。
        /// </param>
        public void SetWorried(bool worried, bool celebrate)
        {
            var wasWorried = _worried;
            _worried = worried;
            if (worryMark != null) worryMark.SetActive(_worried && !_collapsed);
            if (!HasAnimator()) return;

            var first = !_applied;
            _applied = true;

            _animator.SetBool(WorriedBool, _worried);
            if (first)
            {
                // 最初は、人ごとに動きの途中から始め、うなだれている人と起きている人を混ぜます。
                _slumped = _worried && Random.value < 0.4f;
                _animator.SetBool(SlumpBool, _slumped);
                _animator.Play(_slumped ? "Slump" : _worried ? "Worried" : "Idle", 0, Random.value);
                ScheduleNextSwitch(firstTime: true);
                return;
            }

            if (!_worried)
            {
                _slumped = false;
                _animator.SetBool(SlumpBool, false);
                if (celebrate && !_collapsed) StartReaction(VictoryState);
            }
            else if (!wasWorried)
            {
                ScheduleNextSwitch(firstTime: false);
            }
        }

        void Update()
        {
            if (_collapseAt >= 0f && Time.time >= _collapseAt) StartCollapseMotion();
            if (!_worried || _collapsed || !HasAnimator() || Time.time < _nextSwitch) return;
            _slumped = !_slumped;
            _animator.SetBool(SlumpBool, _slumped);
            ScheduleNextSwitch(firstTime: false);
        }

        // 遷移の途中でも、待たずに動きを始めます。
        bool StartReaction(int state)
        {
            if (!_animator.HasState(0, state)) return false;
            _animator.CrossFadeInFixedTime(state, ReactionBlendSeconds, 0, 0f);
            return true;
        }

        bool IsPlaying(int state)
            => _animator.GetCurrentAnimatorStateInfo(0).shortNameHash == state
               || (_animator.IsInTransition(0) && _animator.GetNextAnimatorStateInfo(0).shortNameHash == state);

        void ScheduleNextSwitch(bool firstTime)
        {
            var range = _slumped ? slumpSeconds : uprightSeconds;
            var seconds = Random.Range(range.x, range.y);
            if (firstTime) seconds *= Random.value; // 最初は切り替えの時刻をずらします
            _nextSwitch = Time.time + seconds;
        }

        // FieldStages が Awake より先に呼ぶことがあるので、その場で探します。
        bool HasAnimator() => (_animator != null || (_animator = GetComponentInChildren<Animator>()) != null) && _animator.runtimeAnimatorController != null && _animator.isActiveAndEnabled;
    }
}
