using UnityEngine;

namespace MouthOfGod.Amaze
{
    /// <summary>
    /// 触感フォークの見た目です。先の袋が、食感に合わせて膨らんだり縮んだりします。
    /// </summary>
    /// <remarks>本物のデバイスの写真ではなく、仕組みを見せるための絵です。</remarks>
    public sealed class ForkProp : MonoBehaviour
    {
        private const float LimpWidth = 0.55f;
        private const float LimpHeight = 0.28f;
        private const float FollowPerSecond = 14f;

        [SerializeField]
        [Tooltip("膨らむ袋です。大きさ 1 が満タンです。")]
        private Transform _bulb;

        [SerializeField]
        [Tooltip("先に刺さった雲です。")]
        private GameObject _cloud;

        [SerializeField]
        [Tooltip("親指で押すボタンです。")]
        private Transform _button;

        private float _shownFullness = 1f;
        private Vector3 _buttonScale;
        private Vector3 _cloudScale;
        private Vector3 _fullScale;

        /// <summary>袋の膨らみです。1 で満タン、0 で空です。</summary>
        public float Fullness { get; set; } = 1f;

        /// <summary>袋が上下からつぶされた割合です。0 で元の形、1 で平らです。つぶれた分だけ横へ広がります。</summary>
        public float Squeeze { get; set; }

        /// <summary>袋の位置です。ワールド座標です。</summary>
        public Vector3 BulbPosition => _bulb.position;

        /// <summary>袋の、いまの高さの半分です。単位はメートルです。</summary>
        public float BulbHalfHeight => _bulb.GetComponent<MeshFilter>().sharedMesh.bounds.extents.y * _bulb.lossyScale.y;

        /// <summary>雲が刺さっているかどうかです。</summary>
        public bool HasCloud
        {
            get => _cloud.activeSelf;
            set => _cloud.SetActive(value);
        }

        /// <summary>ボタンの位置です。ワールド座標です。</summary>
        public Vector3 ButtonPosition => _button.position;

        /// <summary>ボタンの大きさを変えて、押した動きを見せます。</summary>
        /// <param name="ratio">元の大きさを 1 とした割合です。</param>
        public void ScaleButton(float ratio)
        {
            _button.localScale = _buttonScale * ratio;
        }

        /// <summary>刺さった雲の大きさを変えます。口に近づけると、元の大きさではフォークが隠れます。</summary>
        /// <param name="ratio">元の大きさを 1 とした割合です。</param>
        public void ScaleCloud(float ratio)
        {
            _cloud.transform.localScale = _cloudScale * ratio;
        }

        private void Awake()
        {
            _buttonScale = _button.localScale;
            _cloudScale = _cloud.transform.localScale;
            _fullScale = _bulb.localScale;
        }

        private void LateUpdate()
        {
            _shownFullness = Mathf.Lerp(_shownFullness, Fullness, 1f - Mathf.Exp(-FollowPerSecond * Time.deltaTime));
            float width = Mathf.Lerp(LimpWidth, 1f, _shownFullness);
            float height = Mathf.Lerp(LimpHeight, 1f, _shownFullness);
            float pulse = 1f + 0.02f * Mathf.Sin(Time.time * 9f);
            _bulb.localScale = Vector3.Scale(_fullScale, new Vector3(width * (1f + Squeeze * 0.45f), height * (1f - Squeeze), width * (1f + Squeeze * 0.45f)) * pulse);
        }
    }
}
