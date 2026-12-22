using MouthOfGod.Core;
using TMPro;
using UnityEngine;
using UnityEngine.Rendering;

namespace MouthOfGod.Miko
{
    /// <summary>
    /// 字幕を、開く巻物に書いて見せます。
    /// </summary>
    /// <remarks>
    /// <para>
    /// 見せるだけの部品です。いつ出していつ消すかは <see cref="MikoSpeech"/> が決めます。
    /// 開く動きも閉じる動きも、セリフの長さには数えません。
    /// </para>
    /// <para>
    /// 見ている人の視線の下に置き、頭の動きをゆっくり追います。
    /// ふだんは、雲や台に埋もれないよう、何よりも手前に描きます。
    /// 食べ物が口から出る間だけは、さらに下がり、目に近い食べ物を字幕の手前に見せます。
    /// </para>
    /// </remarks>
    public sealed class SubtitleScroll : MonoBehaviour
    {
        // 影がはみ出す分だけ、紙の板を外へ広げます。
        private const float ShadowMarginMeters = 0.02f;
        // 文字の左右と上下に空ける余白です。文字の大きさに対する割合です。
        private const float SidePaddingRatio = 0.95f;
        private const float VerticalPaddingRatio = 0.55f;
        // 閉じたときの、左右の軸の間の幅です。2 本の軸が触れ合う幅にします。
        private const float ClosedWidthMeters = 0.015f;
        // TextMeshPro の文字の大きさ 1 は 0.1 m です。
        private const float FontSizePerMeter = 10f;
        // 食べ物をよけるときの速さです。食べ物が膨らみきる前に、道を空けます。
        private const float YieldSpeed = 18f;

        private static readonly int _sizeId = Shader.PropertyToID("_Size");
        private static readonly int _alphaId = Shader.PropertyToID("_Alpha");
        private static readonly int _depthTestId = Shader.PropertyToID("_ZTest");
        // TextMeshPro のシェーダーは、奥行きの比べ方をこの名前で受け取ります。
        private static readonly int _labelDepthTestId = Shader.PropertyToID("unity_GUIZTestMode");

        [SerializeField]
        [Tooltip("置き場所・大きさ・動きの設定です。")]
        private SubtitleSettings _settings;

        [SerializeField]
        [Tooltip("紙です。1 m 四方の板にします。")]
        private Renderer _paper;

        [SerializeField]
        [Tooltip("左の軸です。")]
        private Transform _leftRod;

        [SerializeField]
        [Tooltip("右の軸です。")]
        private Transform _rightRod;

        [SerializeField]
        [Tooltip("軸の中の、巻いた紙です。紙の高さに合わせて伸ばします。")]
        private Transform[] _rolls;

        [SerializeField]
        [Tooltip("軸の上の先です。")]
        private Transform[] _topFinials;

        [SerializeField]
        [Tooltip("軸の下の先です。")]
        private Transform[] _bottomFinials;

        [SerializeField]
        [Tooltip("セリフの文字です。")]
        private TextMeshPro _label;

        private MaterialPropertyBlock _block;
        private Renderer[] _rodRenderers;
        // 奥行きの比べ方は Prefab の材質を書き換えないよう、複製に入れます。
        private Material[] _materials;
        private IFoodSpawner _spawner;
        private Vector2 _size;
        private Vector2 _targetSize;
        private Vector2 _startSize;
        private float _changedAt;
        private float _yieldUntil;
        private bool _isClosing;
        private bool _isBehindNearThings;
        // 頭を遅れて追う、水平の向きと上下の角度（度）です。上下は、下が負です。
        private float _yaw;
        private float _pitch;
        private float _belowGaze;

        /// <summary>セリフを書いて開きます。もう開いていれば、大きさだけ合わせて文を替えます。</summary>
        /// <param name="text">セリフです。長い文は、読みやすい所で行を分けます。</param>
        public void Open(string text)
        {
            bool wasClosed = !gameObject.activeSelf;
            gameObject.SetActive(true);
            _label.fontSize = _settings.TextMeters * FontSizePerMeter;
            _label.text = SubtitleLineBreaker.BreakIntoLines(text, _settings.MaxLineCharacters);
            Vector2 textSize = _label.GetPreferredValues(_label.text, Mathf.Infinity, Mathf.Infinity);
            _targetSize = textSize + 2f * _settings.TextMeters * new Vector2(SidePaddingRatio, VerticalPaddingRatio);
            _label.rectTransform.sizeDelta = _targetSize;
            _startSize = wasClosed ? new Vector2(ClosedWidthMeters, _targetSize.y) : _size;
            _changedAt = Time.time;
            _isClosing = false;
            WatchFoodSpawner();
            if (wasClosed) Place(1f, 1f);
            Animate();
        }

        /// <summary>巻いて閉じ、消します。閉じている間に <see cref="Open"/> を呼ぶと、そこから開き直します。</summary>
        public void Close()
        {
            if (!gameObject.activeSelf || _isClosing) return;
            _isClosing = true;
            _startSize = _size;
            _changedAt = Time.time;
        }

        /// <summary>動きを付けずに、すぐ消します。</summary>
        public void Hide() => gameObject.SetActive(false);

        private void Awake()
        {
            _rodRenderers = CollectRodRenderers();
            _materials = new Material[_rodRenderers.Length + 2];
            for (int i = 0; i < _rodRenderers.Length; i++) _materials[i] = _rodRenderers[i].material;
            _materials[_rodRenderers.Length] = _paper.material;
            _materials[_rodRenderers.Length + 1] = _label.fontMaterial;
            DrawBehindNearThings(false);
        }

        // 頭が動いたあとに置くため、LateUpdate で行います。
        private void LateUpdate()
        {
            Place(_settings.FollowSpeed * Time.deltaTime, YieldSpeed * Time.deltaTime);
            Animate();
        }

        private void OnDestroy()
        {
            if (_spawner != null) _spawner.Spawned -= FoodSpawner_Spawned;
            if (_materials == null) return;
            foreach (Material material in _materials) Destroy(material);
        }

        private void DrawBehindNearThings(bool isBehind)
        {
            _isBehindNearThings = isBehind;
            float depthTest = (float)(isBehind ? CompareFunction.LessEqual : CompareFunction.Always);
            foreach (Material material in _materials)
            {
                material.SetFloat(_depthTestId, depthTest);
                material.SetFloat(_labelDepthTestId, depthTest);
            }
        }

        // リグは場面で入れ替わることがあるので、開くたびに確かめます。
        private void WatchFoodSpawner()
        {
            IFoodSpawner current = PlayerRig.Current != null ? PlayerRig.Current.FoodSpawner : null;
            if (ReferenceEquals(current, _spawner)) return;
            if (_spawner != null) _spawner.Spawned -= FoodSpawner_Spawned;
            _spawner = current;
            if (_spawner != null) _spawner.Spawned += FoodSpawner_Spawned;
        }

        private void FoodSpawner_Spawned(Spawned spawned) => _yieldUntil = Time.time + _settings.YieldSeconds;

        private void Place(float follow, float yieldFollow)
        {
            Camera viewer = Camera.main;
            if (viewer == null) return;
            Transform head = viewer.transform;
            // 真下を見ると視線の水平の向きが決まらないので、頭の右の向きから、体の前の向きを求めます。
            Vector3 front = Vector3.Cross(head.right, Vector3.up).normalized;
            float pitch = Mathf.Asin(Mathf.Clamp(head.forward.y, -1f, 1f)) * Mathf.Rad2Deg;
            float yaw = Mathf.Atan2(front.x, front.z) * Mathf.Rad2Deg;
            _yaw = FollowAngle(_yaw, yaw, follow);
            _pitch = FollowAngle(_pitch, Mathf.Min(pitch, _settings.HighestPitchDegrees), follow);

            bool isYielding = Time.time < _yieldUntil;
            if (isYielding != _isBehindNearThings) DrawBehindNearThings(isYielding);
            float below = isYielding ? Mathf.Max(_settings.YieldDegrees, _settings.BelowGazeDegrees) : _settings.BelowGazeDegrees;
            // よけるときは急ぎ、戻るときは頭を追う速さでゆっくり戻します。
            _belowGaze = Mathf.Lerp(_belowGaze, below, Mathf.Clamp01(isYielding ? yieldFollow : follow));

            // 真下を越えて足元の後ろへ回っても、字幕の上下は変わりません。
            Quaternion rotation = Quaternion.Euler(_belowGaze - _pitch, _yaw, 0f);
            transform.SetPositionAndRotation(head.position + rotation * Vector3.forward * _settings.DistanceMeters, rotation);
        }

        // 頭より遅れて追います。遅れが大きすぎると、見ている物を字幕が横切るので、遅れる角度に上限を付けます。
        private float FollowAngle(float current, float target, float follow)
        {
            float lag = Mathf.DeltaAngle(target, current) * (1f - Mathf.Clamp01(follow));
            return target + Mathf.Clamp(lag, -_settings.MaxLagDegrees, _settings.MaxLagDegrees);
        }

        private void Animate()
        {
            float seconds = _isClosing ? _settings.CloseSeconds : _settings.OpenSeconds;
            float progress = seconds > 0f ? Mathf.Clamp01((Time.time - _changedAt) / seconds) : 1f;
            if (_isClosing && progress >= 1f)
            {
                Hide();
                return;
            }
            float remaining = 1f - progress;
            Vector2 goal = _isClosing ? new Vector2(ClosedWidthMeters, _startSize.y) : _targetSize;
            _size = Vector2.Lerp(goal, _startSize, remaining * remaining);
            float alpha = _isClosing ? Mathf.Clamp01(remaining * 2f) : 1f;
            Draw(alpha);
        }

        private void Draw(float alpha)
        {
            _block ??= new MaterialPropertyBlock();
            _paper.transform.localScale = new Vector3(_size.x + 2f * ShadowMarginMeters, _size.y + 2f * ShadowMarginMeters, 1f);
            _block.Clear();
            _block.SetVector(_sizeId, new Vector4(_size.x, _size.y, ShadowMarginMeters, 0f));
            _block.SetFloat(_alphaId, alpha);
            _paper.SetPropertyBlock(_block);

            _leftRod.localPosition = new Vector3(-0.5f * _size.x, 0f, 0f);
            _rightRod.localPosition = new Vector3(0.5f * _size.x, 0f, 0f);
            foreach (Transform roll in _rolls) roll.localScale = new Vector3(1f, _size.y, 1f);
            foreach (Transform finial in _topFinials) finial.localPosition = new Vector3(0f, 0.5f * _size.y, 0f);
            foreach (Transform finial in _bottomFinials) finial.localPosition = new Vector3(0f, -0.5f * _size.y, 0f);
            _block.Clear();
            _block.SetFloat(_alphaId, alpha);
            foreach (Renderer rod in _rodRenderers) rod.SetPropertyBlock(_block);

            // 紙からはみ出さないよう、紙がほぼ開いてから文字を出します。
            _label.alpha = _isClosing ? alpha * alpha : Mathf.InverseLerp(0.8f, 1f, _size.x / _targetSize.x);
        }

        private Renderer[] CollectRodRenderers()
        {
            Renderer[] left = _leftRod.GetComponentsInChildren<Renderer>();
            Renderer[] right = _rightRod.GetComponentsInChildren<Renderer>();
            var all = new Renderer[left.Length + right.Length];
            left.CopyTo(all, 0);
            right.CopyTo(all, left.Length);
            return all;
        }
    }
}
