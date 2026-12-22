using UnityEngine;

namespace MouthOfGod.Miko
{
    /// <summary>
    /// 字幕の巻物の、置き場所・大きさ・動きの設定です。
    /// </summary>
    /// <remarks>
    /// <para>
    /// アセットは Assets/Data/SubtitleSettings.asset の 1 つだけです。
    /// Play 中に直すと、すぐ効きます。Play を止めても値は残ります。
    /// </para>
    /// <para>
    /// 字幕を出している長さは、ここにはありません。<see cref="MikoSpeech"/> が持ちます。
    /// </para>
    /// </remarks>
    [CreateAssetMenu(fileName = "SubtitleSettings", menuName = "MouthOfGod/Miko/Subtitle Settings")]
    public sealed class SubtitleSettings : ScriptableObject
    {
        [Header("置き場所")]
        [SerializeField]
        [Range(0.4f, 2f)]
        [Tooltip("目から字幕までの距離（m）です。台のすぐそばに立っても、台にめり込まない近さにします。遠くすると、文字は小さく見えます。")]
        private float _distanceMeters = 0.7f;

        [SerializeField]
        [Range(0f, 40f)]
        [Tooltip("視線より下に出す角度（度）です。20 で、見ている台の手前に外れます。小さくすると、見ている村人に重なります。")]
        private float _belowGazeDegrees = 20f;

        [SerializeField]
        [Range(-30f, 60f)]
        [Tooltip("これより上を向いても、字幕は追いません（度）。上を見ている間は、字幕が下へ離れます。")]
        private float _highestPitchDegrees = 10f;

        [SerializeField]
        [Range(0.5f, 10f)]
        [Tooltip("頭の向きを追う速さです。大きいほど早く追いつき、小さいほどゆったり遅れます。")]
        private float _followSpeed = 3f;

        [SerializeField]
        [Range(0f, 30f)]
        [Tooltip("頭から遅れる角度の上限（度）です。大きくすると、頭を速く動かしたときに、見ている物を字幕が横切ります。")]
        private float _maxLagDegrees = 8f;

        [Header("食べ物をよける")]
        [SerializeField]
        [Range(0f, 45f)]
        [Tooltip("食べ物が口から出る間だけ、視線からこの角度（度）まで下がります。食べ物は、視線の下 25 度あたりより上に見えます。")]
        private float _yieldDegrees = 32f;

        [SerializeField]
        [Range(0f, 3f)]
        [Tooltip("食べ物をよけている秒数です。食べ物が目の前を離れるまでの長さにします。0 なら、よけません。")]
        private float _yieldSeconds = 1f;

        [Header("文字")]
        [SerializeField]
        [Range(0.01f, 0.06f)]
        [Tooltip("文字の大きさ（m）です。0.031 で、文字の高さ（1 em）は 0.7 m 先で約 2.5 度に見えます。")]
        private float _textMeters = 0.031f;

        [SerializeField]
        [Range(16, 60)]
        [Tooltip("1 行の文字数の上限です。これを超える文は、句読点を優先して行を分けます。文字を大きくしたら、減らして幅を抑えます。")]
        private int _maxLineCharacters = 34;

        [Header("開く・閉じる")]
        [SerializeField]
        [Range(0f, 1f)]
        [Tooltip("巻物が開く秒数です。長くすると、読み始めが遅れます。")]
        private float _openSeconds = 0.25f;

        [SerializeField]
        [Range(0f, 1f)]
        [Tooltip("巻物が閉じて消える秒数です。次のセリフが来たら、閉じずに開き直します。")]
        private float _closeSeconds = 0.18f;

        public float DistanceMeters => _distanceMeters;
        public float BelowGazeDegrees => _belowGazeDegrees;
        public float HighestPitchDegrees => _highestPitchDegrees;
        public float FollowSpeed => _followSpeed;
        public float MaxLagDegrees => _maxLagDegrees;
        public float YieldDegrees => _yieldDegrees;
        public float YieldSeconds => _yieldSeconds;
        public float TextMeters => _textMeters;
        public int MaxLineCharacters => _maxLineCharacters;
        public float OpenSeconds => _openSeconds;
        public float CloseSeconds => _closeSeconds;
    }
}
