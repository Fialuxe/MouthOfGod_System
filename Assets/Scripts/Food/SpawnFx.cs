using MouthOfGod.Core;
using UnityEngine;

namespace MouthOfGod.Food
{
    /// <summary>
    /// 食べ物が口から出るときの、雲と音を出します。
    /// </summary>
    /// <remarks>
    /// <para>
    /// <see cref="FoodSpawner"/> と同じオブジェクトに付けます。
    /// 口から出始めると、食べ物を乗せる雲（<see cref="FoodCloud"/>）を作り、ベル音を鳴らします。
    /// 食べ物が加速を始めると、息の音を鳴らします。
    /// どちらも <see cref="FoodFlight"/> の知らせで動くので、動きの秒数を直しても合ったままです。
    /// </para>
    /// <para>
    /// ベル音は、続けて生むほど 1 音ずつ高くなります（ペンタトニックの 8 音まで）。
    /// 上がっていく音で、体験者が「うまく続けられている」と気づけるようにするためです。
    /// 間が <c>Combo Window Seconds</c> より空くと、いちばん低い音に戻ります。
    /// 音はコードで作るので、音声ファイルは要りません。
    /// </para>
    /// <para>
    /// 届いたときの反応は <c>DeliveryFx</c>（Village）が出します。
    /// こちらの音は高く短く、見た目は雲にして、「生まれた」と「届いた」を区別できるようにしています。
    /// </para>
    /// </remarks>
    [RequireComponent(typeof(FoodSpawner))]
    public sealed class SpawnFx : MonoBehaviour
    {
        private const int SampleRate = 44100;
        private const float ChimeDurationSeconds = 0.45f;
        private const float BaseFrequencyHertz = 659.25f;
        private const float BreathFadeSeconds = 0.35f;
        private const float BreathLowCutoffHertz = 500f;
        private const float BreathHighCutoffHertz = 2800f;

        // 長調ペンタトニックの音程です。半音の数で表します。
        private static readonly int[] ChimeSemitones = { 0, 2, 4, 7, 9, 12, 14, 16 };

        [SerializeField]
        [Tooltip("食べ物を乗せる雲（Assets/Prefabs/Effects/FoodCloud）です。空なら雲を出しません。")]
        private FoodCloud _cloudPrefab;

        [SerializeField]
        [Range(0f, 1f)]
        [Tooltip("ベル音の大きさです（0〜1）。0 なら音を出しません。")]
        private float _volume = 0.7f;

        [SerializeField]
        [Range(0f, 1f)]
        [Tooltip("食べ物が飛び出すときの、息の音の大きさです（0〜1）。0 なら音を出しません。")]
        private float _breathVolume = 0.5f;

        [SerializeField]
        [Min(0f)]
        [Tooltip("この秒数以内に続けて生むと、音が 1 音ずつ高くなります。")]
        private float _comboWindowSeconds = 6f;

        private FoodSpawner _spawner;
        private AudioClip[] _chimes;
        private AudioClip _breath;

        // いまの _breath が、いちばん大きくなるまでの秒数です。設定と違えば作り直します。
        private float _breathPeakSeconds;
        private int _comboIndex = -1;
        private float _lastSpawnTime = float.NegativeInfinity;

        private void Awake()
        {
            _spawner = GetComponent<FoodSpawner>();
            _chimes = new AudioClip[ChimeSemitones.Length];
            for (int i = 0; i < _chimes.Length; i++)
            {
                _chimes[i] = CreateBellChime(ChimeSemitones[i]);
            }
        }

        private void OnEnable()
        {
            _spawner.Spawned += FoodSpawner_Spawned;
            _spawner.FlightStarted += FoodSpawner_FlightStarted;
        }

        private void OnDisable()
        {
            _spawner.Spawned -= FoodSpawner_Spawned;
            _spawner.FlightStarted -= FoodSpawner_FlightStarted;
        }

        private void OnDestroy()
        {
            Destroy(_breath);
            if (_chimes == null)
            {
                return;
            }

            foreach (AudioClip chime in _chimes)
            {
                Destroy(chime);
            }
        }

        private void FoodSpawner_Spawned(Spawned spawned)
        {
            PlayChimeAt(spawned.Position);
        }

        private void FoodSpawner_FlightStarted(FoodFlight flight)
        {
            flight.Released += Flight_Released;
            if (_cloudPrefab != null)
            {
                Instantiate(_cloudPrefab).CarryFood(flight, _spawner.Mouth);
            }
        }

        private void Flight_Released(FoodFlight flight)
        {
            PlayBreathAt(flight.Center);
        }

        private void PlayBreathAt(Vector3 position)
        {
            if (_breathVolume <= 0f)
            {
                return;
            }

            float peakSeconds = _spawner.LaunchSettings.AccelerateSeconds;
            if (_breath == null || !Mathf.Approximately(_breathPeakSeconds, peakSeconds))
            {
                Destroy(_breath);
                _breath = CreateBreath(peakSeconds);
                _breathPeakSeconds = peakSeconds;
            }

            AudioSource.PlayClipAtPoint(_breath, position, _breathVolume);
        }

        private void PlayChimeAt(Vector3 position)
        {
            _comboIndex = NextComboIndex(_comboIndex, Time.unscaledTime - _lastSpawnTime);
            _lastSpawnTime = Time.unscaledTime;
            if (_volume > 0f)
            {
                AudioSource.PlayClipAtPoint(_chimes[_comboIndex], position, _volume);
            }
        }

        // 間が空いたら 0 に戻し、続けているあいだは最後の音で止める。
        private int NextComboIndex(int previousIndex, float secondsSinceLastSpawn)
        {
            if (previousIndex < 0 || secondsSinceLastSpawn > _comboWindowSeconds)
            {
                return 0;
            }

            return Mathf.Min(previousIndex + 1, ChimeSemitones.Length - 1);
        }

        // 立ち上がりが速く、倍音のぶんだけ先に消える音にして、ベルらしく聞かせる。
        private static AudioClip CreateBellChime(int semitonesAboveBase)
        {
            float frequency = BaseFrequencyHertz * Mathf.Pow(2f, semitonesAboveBase / 12f);
            int sampleCount = Mathf.CeilToInt(SampleRate * ChimeDurationSeconds);
            var samples = new float[sampleCount];
            for (int i = 0; i < sampleCount; i++)
            {
                float seconds = i / (float)SampleRate;
                float phase = 2f * Mathf.PI * frequency * seconds;
                float attack = Mathf.Clamp01(seconds / 0.004f);
                float body = Mathf.Sin(phase) * Mathf.Exp(-seconds * 8f);
                float overtone = 0.4f * Mathf.Sin(2f * phase) * Mathf.Exp(-seconds * 14f);
                float shimmer = 0.2f * Mathf.Sin(3f * phase) * Mathf.Exp(-seconds * 22f);
                samples[i] = 0.5f * attack * (body + overtone + shimmer);
            }

            AudioClip chime = AudioClip.Create("SpawnChime", sampleCount, 1, SampleRate, false);
            chime.SetData(samples, 0);
            return chime;
        }

        // 食べ物がいちばん速くなるときに、いちばん大きく明るく聞こえる息の音にする。
        private static AudioClip CreateBreath(float peakSeconds)
        {
            int sampleCount = Mathf.CeilToInt(SampleRate * (peakSeconds + BreathFadeSeconds));
            var samples = new float[sampleCount];
            var noise = new System.Random(Seed: 387);
            float smoothed = 0f;
            float smoothedTwice = 0f;
            float loudest = 0f;
            for (int i = 0; i < sampleCount; i++)
            {
                float seconds = i / (float)SampleRate;
                float strength = seconds < peakSeconds
                    ? Mathf.Pow(seconds / peakSeconds, 2f)
                    : Mathf.Pow(1f - (seconds - peakSeconds) / BreathFadeSeconds, 2f);
                float cutoffHertz = Mathf.Lerp(BreathLowCutoffHertz, BreathHighCutoffHertz, strength);
                float follow = 1f - Mathf.Exp(-2f * Mathf.PI * cutoffHertz / SampleRate);
                smoothed += follow * ((float)noise.NextDouble() * 2f - 1f - smoothed);
                smoothedTwice += follow * (smoothed - smoothedTwice);
                samples[i] = smoothedTwice * strength;
                loudest = Mathf.Max(loudest, Mathf.Abs(samples[i]));
            }

            for (int i = 0; i < sampleCount; i++)
            {
                samples[i] *= 0.8f / loudest;
            }

            AudioClip breath = AudioClip.Create("SpawnBreath", sampleCount, 1, SampleRate, false);
            breath.SetData(samples, 0);
            return breath;
        }
    }
}
