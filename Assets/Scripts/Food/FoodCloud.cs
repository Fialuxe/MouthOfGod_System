using UnityEngine;

namespace MouthOfGod.Food
{
    /// <summary>
    /// 口から出る食べ物を乗せる雲です。食べ物が飛ぶと破れ、尾だけが後ろに付いていきます。
    /// </summary>
    /// <remarks>
    /// <para>
    /// 雲の Prefab（FoodCloud）の一番上に付けます。
    /// <see cref="SpawnFx"/> が食べ物ごとに 1 つ作り、<see cref="CarryFood"/> を呼びます。
    /// 食べ物が着地するか消えると、尾を縮めて自分を消します。
    /// </para>
    /// <para>
    /// 口は、目のカメラに写りません。
    /// 見せている間は、尾の端をいまの口の位置に付け続けて、口から出たことを示します。
    /// </para>
    /// <para>
    /// 雲と尾は、食べ物の下にだけ置きます。飛んでいる間の尾は、来た道ではなく口の方へ伸ばします。
    /// 体験者は食べ物を真後ろから見るので、来た道に沿って伸ばすと、尾が目の前に重なって食べ物を隠すためです。
    /// </para>
    /// </remarks>
    public sealed class FoodCloud : MonoBehaviour
    {
        // 散った切れ端が消えるまで、本体を残しておく秒数です。
        private const float FadeOutSeconds = 1.5f;

        // 雲と尾の形は、横幅のこの割合だけ、食べ物の底より下げます。
        // 形が原点より上にも少し出ているのと、遠くでは目と口の高さの差が小さく見えて、尾が食べ物に重なるためです。
        private const float HeadTopRatio = 0.065f;
        private const float TailTopRatio = 0.16f;

        [SerializeField]
        [Tooltip("食べ物を下から支える雲です。横幅が 1 の形を入れます。")]
        private Transform _head;

        [SerializeField]
        [Tooltip("雲の尾です。前の端が原点で、後ろへ長さ 1 の形を入れます。")]
        private Transform _tail;

        [SerializeField]
        [Tooltip("食べ物が飛び出すときに、外へ散る雲の切れ端です。")]
        private ParticleSystem _burst;

        [SerializeField]
        [Range(1f, 3f)]
        [Tooltip("雲の横幅を、食べ物の長い辺の何倍にするかです。大きくすると目立ちますが、下を見たときに狙う先を隠しやすくなります。")]
        private float _widthRatio = 1.6f;

        [SerializeField]
        [Range(0.05f, 0.3f)]
        [Tooltip("雲の横幅の下限（m）です。栗や貝のような小さい食べ物でも、雲が見えるようにします。")]
        private float _minWidth = 0.11f;

        [SerializeField]
        [Min(0.01f)]
        [Tooltip("口から出てから、雲が開ききるまでの秒数です。")]
        private float _openSeconds = 0.3f;

        [SerializeField]
        [Min(0.01f)]
        [Tooltip("飛び出したとき、雲が破れて消えるまでの秒数です。尾が口から離れる秒数も同じです。")]
        private float _breakSeconds = 0.2f;

        [SerializeField]
        [Range(0f, 0.5f)]
        [Tooltip("飛んでいる間の尾の長さです。何秒前にいた所まで伸ばすかで決めます。0.12 なら、4 m/s のとき 0.48 m です。")]
        private float _tailSeconds = 0.12f;

        private FoodFlight _flight;
        private Transform _mouth;
        private Quaternion _facing;
        private Vector3 _tailFront;
        private Vector3 _tailEnd;
        private Vector3 _mouthAtRelease;
        private float _width;
        private float _ageSeconds;
        private float _flyingSeconds;
        private float _closingSeconds;
        private bool _isReleased;
        private bool _isClosing;

        private void LateUpdate()
        {
            if (_flight == null)
            {
                CloseTail();
            }
            else
            {
                FollowFood();
            }

            PlaceTail();
        }

        private void OnDestroy()
        {
            StopListening();
        }

        /// <summary>
        /// 食べ物を乗せて、口から出てくる所から見せ始めます。
        /// </summary>
        /// <param name="flight">乗せる食べ物です。<see langword="null"/> は渡せません。</param>
        /// <param name="mouth">口です。見せている間、尾の端を付けます。<see langword="null"/> は渡せません。</param>
        /// <remarks>
        /// どちらの参照も、食べ物が着地するまで持ちます。
        /// </remarks>
        public void CarryFood(FoodFlight flight, Transform mouth)
        {
            _flight = flight;
            _mouth = mouth;
            _facing = flight.Facing;
            _flight.Released += Flight_Released;
            _flight.Landed += Flight_Landed;
            FollowFood();
            PlaceTail();
        }

        private void FollowFood()
        {
            _ageSeconds += Time.deltaTime;
            Vector2 foodSize = _flight.VisibleSize;
            Vector3 center = _flight.Center;
            Vector3 up = _facing * Vector3.up;
            Vector3 foodBottom = center - up * (foodSize.y * 0.5f);

            // 雲は飛び出した所で破れます。食べ物と一緒には飛びません。
            if (!_isReleased)
            {
                _width = Mathf.Max(_minWidth, foodSize.x * _widthRatio);
                _head.SetPositionAndRotation(foodBottom - up * (_width * HeadTopRatio), _facing);
            }

            float opened = Mathf.SmoothStep(0f, 1f, _ageSeconds / _openSeconds);
            float broken = _isReleased ? Mathf.Clamp01(_flyingSeconds / _breakSeconds) : 0f;
            _head.localScale = Vector3.one * (_width * opened * (1f - broken));

            _tailFront = foodBottom - up * (_width * TailTopRatio);
            if (!_isReleased)
            {
                _tailEnd = _mouth != null ? _mouth.position : _tailEnd;
                return;
            }

            _flyingSeconds += Time.deltaTime;
            Vector3 streamingEnd = Vector3.MoveTowards(
                _tailFront,
                _mouthAtRelease,
                _flight.Velocity.magnitude * _tailSeconds);
            _tailEnd = Vector3.Lerp(_mouthAtRelease, streamingEnd, Mathf.SmoothStep(0f, 1f, broken));
        }

        private void CloseTail()
        {
            if (!_isClosing)
            {
                _isClosing = true;
                _head.localScale = Vector3.zero;
                Destroy(gameObject, FadeOutSeconds);
            }

            _closingSeconds += Time.deltaTime;
            _tailEnd = Vector3.Lerp(_tailEnd, _tailFront, Mathf.Clamp01(_closingSeconds / _breakSeconds));
        }

        private void PlaceTail()
        {
            Vector3 along = _tailFront - _tailEnd;
            float length = along.magnitude;
            bool isVisible = length > 0.001f;
            _tail.gameObject.SetActive(isVisible);
            if (!isVisible)
            {
                return;
            }

            float opened = Mathf.SmoothStep(0f, 1f, _ageSeconds / _openSeconds);
            float thickness = _width * opened;
            _tail.SetPositionAndRotation(_tailFront, Quaternion.LookRotation(along, _facing * Vector3.up));
            _tail.localScale = new Vector3(thickness, thickness, length);
        }

        private void StopListening()
        {
            if (_flight == null)
            {
                return;
            }

            _flight.Released -= Flight_Released;
            _flight.Landed -= Flight_Landed;
        }

        private void Flight_Released(FoodFlight flight)
        {
            FollowFood();
            _isReleased = true;
            _mouthAtRelease = _tailEnd;
            _burst.transform.SetPositionAndRotation(flight.Center, _facing);
            _burst.transform.localScale = Vector3.one * _width;
            _burst.Play(withChildren: true);
        }

        private void Flight_Landed()
        {
            // 前のコマの位置のままにすると、縮む尾が、先へ進んだ食べ物に重なります。
            FollowFood();
            StopListening();
            _flight = null;
        }
    }
}
