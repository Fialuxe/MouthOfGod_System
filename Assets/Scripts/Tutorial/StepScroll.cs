using UnityEngine;

namespace MouthOfGod.Tutorial
{
    /// <summary>チュートリアルの 1 段を説明する掛け軸です。いまの段を明るくし、済んだ段に朱の印を押します。</summary>
    public sealed class StepScroll : MonoBehaviour
    {
        static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");

        public enum Look { Waiting, Now, Done }

        [Tooltip("明るさを変える掛け軸です。")]
        [SerializeField] Renderer scroll;

        [Tooltip("掛け軸の中の文字と絵です。待っている段では薄くします。")]
        [SerializeField] CanvasGroup contents;

        [Tooltip("済んだときに押す朱の印です。")]
        [SerializeField] Transform seal;

        [Tooltip("まだの段の明るさです。1 で、いまの段と同じです。")]
        [SerializeField, Range(0f, 1f)] float waitingBrightness = 0.72f;

        [Tooltip("まだの段の、文字の濃さです。")]
        [SerializeField, Range(0f, 1f)] float waitingTextAlpha = 0.3f;

        [Tooltip("いまの段を、体験者の方へ出す距離です。単位はメートルです。")]
        [SerializeField, Min(0f)] float forwardMeters = 0.45f;

        [Tooltip("見た目が変わる速さです（1/秒）。")]
        [SerializeField, Min(0.1f)] float speed = 4f;

        MaterialPropertyBlock _block;
        Look _look = Look.Waiting;
        Vector3 _home;
        float _bright;
        float _forward;
        float _sealAge;

        void Awake()
        {
            _home = transform.localPosition;
            _bright = waitingBrightness;
            seal.gameObject.SetActive(false);
        }

        /// <summary>見せ方を決めます。同じ見せ方なら何もしません。</summary>
        public void Set(Look look)
        {
            if (look == _look) return;
            _look = look;
            _sealAge = 0f;
            seal.gameObject.SetActive(look == Look.Done);
        }

        void Update()
        {
            float step = 1f - Mathf.Exp(-speed * Time.deltaTime);
            _bright = Mathf.Lerp(_bright, _look == Look.Waiting ? waitingBrightness : 1f, step);
            _forward = Mathf.Lerp(_forward, _look == Look.Now ? forwardMeters : 0f, step);
            contents.alpha = Mathf.Lerp(contents.alpha, _look == Look.Waiting ? waitingTextAlpha : 1f, step);
            transform.localPosition = _home + Vector3.back * _forward;

            _block ??= new MaterialPropertyBlock();
            _block.SetColor(BaseColorId, new Color(_bright, _bright, _bright));
            scroll.SetPropertyBlock(_block);

            if (_look != Look.Done) return;
            // 印は、大きい状態から勢いよく押し付けます。
            _sealAge += Time.deltaTime;
            float t = Mathf.Clamp01(_sealAge / 0.22f);
            seal.localScale = Vector3.one * Mathf.Lerp(2.2f, 1f, t * t);
        }
    }
}
