using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// 本編が始まる前の、始まりの合図の設定です。
    /// </summary>
    /// <remarks>
    /// <para>
    /// アセットは Assets/Resources/MainOpeningSettings.asset の 1 つだけです。<see cref="MainGame"/> が読みます。
    /// シーンの欄につながないのは、共有の Main シーンを変えずに、値と声を直せるようにするためです。
    /// </para>
    /// <para>Play 中に直すと、次に本編を始めたときから効きます。Play を止めても値は残ります。</para>
    /// </remarks>
    [CreateAssetMenu(fileName = "MainOpeningSettings", menuName = "MouthOfGod/Flow/Main Opening Settings")]
    public sealed class MainOpeningSettings : ScriptableObject
    {
        private const string ResourceName = "MainOpeningSettings";

        [SerializeField]
        [Tooltip("オンなら、本編の前に始まりの合図を入れます。オフなら、霞が晴れるとすぐ時計が進みます。本編だけを短く撮るときにオフにします。")]
        private bool _playsOpening = true;

        [SerializeField]
        [Range(0f, 3f)]
        [Tooltip("霞が晴れてから、巫女が話し始めるまでの秒数です。景色を見渡す間です。")]
        private float _lookSeconds = 0.8f;

        [SerializeField]
        [Tooltip("巫女が、本編が始まることを伝えるセリフです。")]
        private string _line = "The village still suffers. Now, help them all!";

        [SerializeField]
        [Tooltip("上のセリフの声です。空なら字幕だけです。")]
        private AudioClip _voice;

        [SerializeField]
        [Range(0.2f, 2f)]
        [Tooltip("拍子木が 1 回鳴ってから、次に鳴るまでの、最初の間（秒）です。1 回鳴るごとに、1 つの場所の絵馬が上がります。")]
        private float _firstBeatSeconds = 0.75f;

        [SerializeField]
        [Range(0.2f, 2f)]
        [Tooltip("最後の間（秒）です。最初の間より短くすると、だんだん速くなり、始まりが近いと伝わります。")]
        private float _lastBeatSeconds = 0.5f;

        [SerializeField]
        [Range(0f, 1f)]
        [Tooltip("拍子木と、始まりの太鼓の音の大きさです（0〜1）。0 なら音を出しません。")]
        private float _volume = 0.6f;

        /// <summary>始まりの合図を入れるなら <see langword="true"/> です。</summary>
        public bool PlaysOpening => _playsOpening;

        /// <summary>霞が晴れてから、巫女が話し始めるまでの秒数です。</summary>
        public float LookSeconds => _lookSeconds;

        /// <summary>本編が始まることを伝えるセリフです。</summary>
        public string Line => _line;

        /// <summary><see cref="Line"/> の声です。</summary>
        /// <value>空なら <see langword="null"/> で、字幕だけになります。</value>
        public AudioClip Voice => _voice;

        /// <summary>拍子木と太鼓の音の大きさ（0〜1）です。</summary>
        public float Volume => _volume;

        /// <summary>拍子木が鳴ってから、次の拍子木か太鼓までの秒数を返します。</summary>
        /// <param name="index">何回目の拍子木かです。0 から数えます。</param>
        /// <param name="count">拍子木を鳴らす回数です。</param>
        public float BeatSeconds(int index, int count)
            => Mathf.Lerp(_firstBeatSeconds, _lastBeatSeconds, count > 1 ? index / (float)(count - 1) : 1f);

        /// <summary>設定のアセットを読みます。</summary>
        /// <returns>読んだ設定です。アセットが無ければ警告を出し、既定の値を返します。<see langword="null"/> は返しません。</returns>
        public static MainOpeningSettings Load()
        {
            var settings = Resources.Load<MainOpeningSettings>(ResourceName);
            if (settings != null)
            {
                return settings;
            }

            Debug.LogWarning("[MainOpeningSettings] Assets/Resources/" + ResourceName + ".asset がないので、既定の値を使います。");
            return CreateInstance<MainOpeningSettings>();
        }
    }
}
