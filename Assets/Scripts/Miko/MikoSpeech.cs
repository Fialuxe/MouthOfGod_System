using UnityEngine;

namespace MouthOfGod.Miko
{
    /// <summary>
    /// 巫女にしゃべらせます。渡したセリフの字幕を出し、音声を鳴らします。
    /// </summary>
    /// <remarks>
    /// <para>
    /// 表情と指さしは、ここでは扱いません。<see cref="MikoController"/> が一緒に動かします。
    /// 字幕の見た目と置き場所は、<see cref="SubtitleScroll"/> が受け持ちます。
    /// </para>
    /// <para>
    /// しゃべっている最中に次のセリフが来たら、いまのセリフを少し見せてから切り上げます。
    /// 待つのは、いちばん新しい 1 つだけです。
    /// </para>
    /// </remarks>
    public sealed class MikoSpeech : MonoBehaviour
    {
        [SerializeField] AudioSource voiceSource;
        [Tooltip("字幕の巻物の Prefab（Assets/Prefabs/Miko/Subtitle/SubtitleScroll.prefab）。空なら、声だけ鳴らす。見た目と置き場所は Assets/Data/SubtitleSettings.asset で直す")]
        [SerializeField] SubtitleScroll subtitlePrefab;
        [Tooltip("字幕の長さ（秒）= 文字数 × この値 + 余白。Seconds が 0 で、音声もないときに使う。英語を読む速さの目安")]
        [SerializeField, Min(0f)] float secondsPerCharacter = 0.06f;
        [Tooltip("字幕の長さの余白（秒）。読み始めるまでの間")]
        [SerializeField, Min(0f)] float subtitlePaddingSeconds = 1.5f;
        [Tooltip("字幕の長さの下限（秒）。短いセリフでも、これだけは出す")]
        [SerializeField, Min(0f)] float minSubtitleSeconds = 2f;
        [Tooltip("言っている最中に次のセリフが来たとき、いまのセリフを最低これだけ（秒）は見せてから、次のセリフに移る")]
        [SerializeField, Min(0f)] float minShowSeconds = 1f;

        SubtitleScroll _subtitle;
        float _hideAt;
        readonly MikoLineQueue _queue = new MikoLineQueue();
        float _shownAt;

        bool Busy => IsSpeaking;

        /// <summary>字幕を出している間 <see langword="true"/> です。</summary>
        public bool IsSpeaking { get; private set; }

        /// <summary>渡したセリフをしゃべります。</summary>
        /// <param name="line">しゃべるセリフです。</param>
        /// <returns>
        /// 受け付けたら <see langword="true"/> です。<paramref name="line"/> が <see langword="null"/> なら <see langword="false"/> です。
        /// </returns>
        /// <remarks>
        /// しゃべっている最中なら、いまのセリフを少し見せてから、このセリフに移ります。
        /// </remarks>
        public bool Say(MikoLine line)
        {
            if (line == null) return false;
            if (!Busy) Speak(line);
            else if (IsSpeaking)
            {
                _queue.Enqueue(line);
                _hideAt = MikoLineQueue.CutAt(_hideAt, _shownAt, minShowSeconds, Time.time);
            }
            return true;
        }

        /// <summary>しゃべるのをやめて、字幕を消します。待っているセリフも捨てます。</summary>
        public void Hush()
        {
            _queue.Clear();
            Stop();
        }

        void Stop()
        {
            if (voiceSource != null) voiceSource.Stop();
            IsSpeaking = false;
            // 閉じる動きは見た目だけです。このあとすぐ次のセリフを始めても、待たせません。
            if (_subtitle != null) _subtitle.Close();
        }

        void Speak(MikoLine line)
        {
            Stop();
            Begin(line);
        }

        void Begin(MikoLine line)
        {
            IsSpeaking = true;
            // 巫女の子にはしません。巫女の大きさを変えても、字幕の大きさが変わらないようにするためです。
            if (_subtitle == null && subtitlePrefab != null) _subtitle = Instantiate(subtitlePrefab);
            if (_subtitle != null) _subtitle.Open(line.text);

            var duration = line.seconds;
            if (line.voice != null && voiceSource != null)
            {
                voiceSource.Stop();
                voiceSource.clip = line.voice;
                voiceSource.Play();
                if (duration <= 0f) duration = line.voice.length + 0.5f;
            }
            if (duration <= 0f) duration = Mathf.Max(minSubtitleSeconds, (line.text?.Length ?? 0) * secondsPerCharacter + subtitlePaddingSeconds);
            _shownAt = Time.time;
            _hideAt = _shownAt + duration;
        }

        void Update()
        {
            if (!IsSpeaking || Time.time < _hideAt) return;
            Stop();
            if (_queue.HasWaiting) Speak(_queue.Dequeue());
        }

        void OnDestroy()
        {
            if (_subtitle != null) Destroy(_subtitle.gameObject);
        }

        void OnDisable()
        {
            IsSpeaking = false;
            if (_subtitle != null) _subtitle.Hide();
        }

        [ContextMenu("テスト: 話す")]
        void TestSay() => Say(new MikoLine { text = "Long time no see, our god!" });
    }
}
