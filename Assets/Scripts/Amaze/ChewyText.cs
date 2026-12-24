using TMPro;
using UnityEngine;

namespace MouthOfGod.Amaze
{
    /// <summary>文字を、口のどの部分より手前に描くかです。</summary>
    public enum TextLayer
    {
        /// <summary>歯だけが文字を隠します。口が閉じると、歯が文字を噛み切って見えます。</summary>
        BehindTeeth,

        /// <summary>何にも隠れません。読ませたい説明に使います。</summary>
        InFront,
    }

    /// <summary>
    /// 1 文字ずつ弾んで出て、つぶれたり伸びたりする文字です。
    /// </summary>
    /// <remarks>
    /// 村・村人・唇には隠れません。歯に隠れるかどうかは <see cref="Layer"/> で選びます。
    /// TextMeshPro（画面用でない方）と同じオブジェクトに付けます。
    /// フォントの材質は、奥行きを見ない Distance Field Overlay にします。
    /// </remarks>
    [RequireComponent(typeof(TextMeshPro))]
    [DefaultExecutionOrder(400)]
    public sealed class ChewyText : MonoBehaviour
    {
        private const float PopSeconds = 0.22f;
        private const float Overshoot = 2.2f;

        // 歯の材質は 3010 で描きます。その前に描くか、後に描くかで、歯との重なりが決まります。
        private const int BehindTeethQueue = 3005;
        private const int InFrontQueue = 3020;

        [SerializeField]
        [Tooltip("次の文字が出るまでの秒数です。0 なら、全部が同時に出ます。")]
        [Min(0f)]
        private float _staggerSeconds = 0.018f;

        [SerializeField]
        [Tooltip("文字がゆらゆら動く大きさです。文字の高さを 1 とした割合です。")]
        [Range(0f, 0.2f)]
        private float _wobble = 0.02f;

        private TextMeshPro _label;
        private float _shownAt;

        /// <summary>縦のつぶれ具合です。0 で普通、1 で平らになります。負の値では縦に伸びます。</summary>
        public float Squash { get; set; }

        /// <summary>歯との重なり方です。</summary>
        public TextLayer Layer
        {
            set => Label.fontMaterial.renderQueue = value == TextLayer.InFront ? InFrontQueue : BehindTeethQueue;
        }

        private TextMeshPro Label => _label != null ? _label : _label = GetComponent<TextMeshPro>();

        private void Awake()
        {
            Layer = TextLayer.InFront;
        }

        private void LateUpdate()
        {
            DeformLetters();
        }

        /// <summary>文字を差し替え、最初の文字から弾ませて出します。</summary>
        /// <param name="message">出す文です。空なら、何も見えなくなります。</param>
        /// <param name="color">文字の色です。</param>
        public void ShowMessage(string message, Color color)
        {
            Label.text = message;
            Label.color = color;
            Squash = 0f;
            _shownAt = Time.time;
            DeformLetters();
        }

        /// <summary>文字を消します。</summary>
        public void ClearMessage()
        {
            ShowMessage(string.Empty, Color.white);
        }

        private void DeformLetters()
        {
            Label.ForceMeshUpdate();
            TMP_TextInfo info = Label.textInfo;
            int visibleIndex = 0;
            for (int i = 0; i < info.characterCount; i++)
            {
                TMP_CharacterInfo letter = info.characterInfo[i];
                if (!letter.isVisible)
                {
                    continue;
                }

                float age = Time.time - _shownAt - visibleIndex * _staggerSeconds;
                float phase = Time.time * 5f + visibleIndex * 1.7f;
                visibleIndex++;
                DeformLetter(info.meshInfo[letter.materialReferenceIndex].vertices, letter, GetPopScale(age), phase);
            }

            Label.UpdateVertexData(TMP_VertexDataUpdateFlags.Vertices);
        }

        private void DeformLetter(Vector3[] vertices, TMP_CharacterInfo letter, float scale, float phase)
        {
            float height = Label.fontSize * 0.1f;
            var bottom = new Vector3((letter.bottomLeft.x + letter.topRight.x) * 0.5f, letter.baseLine, 0f);
            var stretch = new Vector3(scale * (1f + Squash * 0.5f), scale * (1f - Squash), 1f);
            Quaternion tilt = Quaternion.Euler(0f, 0f, Mathf.Sin(phase) * _wobble * 90f);
            Vector3 lift = Vector3.up * (Mathf.Sin(phase * 0.8f) * _wobble * height);
            for (int corner = 0; corner < 4; corner++)
            {
                int index = letter.vertexIndex + corner;
                vertices[index] = bottom + lift + tilt * Vector3.Scale(vertices[index] - bottom, stretch);
            }
        }

        private static float GetPopScale(float age)
        {
            float progress = Mathf.Clamp01(age / PopSeconds);
            float remaining = progress - 1f;
            return progress <= 0f ? 0f : 1f + (Overshoot + 1f) * remaining * remaining * remaining + Overshoot * remaining * remaining;
        }
    }
}
