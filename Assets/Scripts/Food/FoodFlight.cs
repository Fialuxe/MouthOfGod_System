using System;
using UnityEngine;

namespace MouthOfGod.Food
{
    /// <summary>
    /// 生まれた食べ物を、口の前でゆっくり見せてから、加速して飛ばします。
    /// </summary>
    /// <remarks>
    /// <para>
    /// <see cref="FoodSpawner"/> が、生んだ食べ物に付けます。
    /// 動きの値は <see cref="FoodLaunchSettings"/> が持ちます。
    /// </para>
    /// <para>
    /// 知らせは、<see cref="Released"/>、<see cref="Landed"/> の順に 1 回ずつ出ます。
    /// 着地の前に食べ物が消されると、<see cref="Landed"/> は出ません。
    /// 雲と音は、この知らせに合わせて動きます。
    /// </para>
    /// </remarks>
    [RequireComponent(typeof(Rigidbody))]
    public sealed class FoodFlight : MonoBehaviour
    {
        private enum FlightPhase
        {
            Showing,
            Flying,
            Landed,
        }

        /// <summary>見せ終わり、加速を始めるときに出ます。</summary>
        public event Action<FoodFlight> Released;

        /// <summary>飛んでいる食べ物が、初めて何かに当たったときに出ます。</summary>
        public event Action Landed;

        // 口の大きさから膨らんで見えるよう、この割合の大きさから始めます。
        private const float BirthScale = 0.2f;

        // 見せる秒数のうち、この割合までに膨らみきります。残りは、形をはっきり見せます。
        private const float GrowPortion = 0.4f;

        // 高さが横の長さのこの割合より薄い食べ物（魚・貝）は、この角度だけ起こします。
        // 真横から見ると細い線にしか見えず、何が出たか分からないためです。
        private const float ThinRatio = 0.6f;
        private const float ThinTiltDegrees = 60f;

        private FoodLaunchSettings _settings;
        private Rigidbody _body;
        private FlightPhase _phase;
        private Vector3 _mouthPosition;
        private Quaternion _facing;
        private Vector3 _fullScale;
        private Vector3 _boxCenter;
        private Vector2 _shownSize;
        private float _showScale;
        private float _sideTurnDegrees;
        private Quaternion _tilt;
        private float _currentScale;
        private float _elapsedSeconds;
        private float _acceleratedPortion;

        /// <summary>まだどこにも着いていない間は <see langword="true"/> です。口の前で見せている間も含みます。</summary>
        public bool IsFlying => _phase != FlightPhase.Landed;

        /// <summary>食べ物の当たり判定の中心です。ワールド座標です。</summary>
        public Vector3 Center => transform.TransformPoint(_boxCenter);

        /// <summary>飛ばす向きです。前が顔の向き、上が顔の上です。</summary>
        public Quaternion Facing => _facing;

        /// <summary>いまの速度（m/s）です。口の前で見せている間は 0 です。</summary>
        public Vector3 Velocity => _phase == FlightPhase.Showing ? Vector3.zero : _body.linearVelocity;

        /// <summary>口の前で見せるときの向きで測った、いまの大きさ（m）です。x が横、y が高さです。</summary>
        public Vector2 VisibleSize => _shownSize * _currentScale;

        private void Update()
        {
            // 描画のたびに動かします。物理の周期（1 秒に 50 回）で動かすと、目の前ではかくつきが目立つためです。
            if (_phase == FlightPhase.Showing)
            {
                ShowInFrontOfMouth();
            }
        }

        private void FixedUpdate()
        {
            if (_phase == FlightPhase.Flying)
            {
                AccelerateAndFall();
            }
        }

        private void OnCollisionEnter(Collision collision)
        {
            if (_phase == FlightPhase.Flying)
            {
                LandWithoutSliding();
            }
        }

        /// <summary>
        /// 口の前で見せ始めます。食べ物に付けた直後に、1 回だけ呼びます。
        /// </summary>
        /// <param name="settings">動きの設定です。<see langword="null"/> は渡せません。</param>
        /// <param name="mouth">口です。前が飛ばす向きです。<see langword="null"/> は渡せません。</param>
        /// <remarks>
        /// 口の位置と向きは、呼んだときの値を使い続けます。
        /// 見せている間に体験者が食べ物を目で追っても、狙いがずれないようにするためです。
        /// </remarks>
        public void ShowThenLaunch(FoodLaunchSettings settings, Transform mouth)
        {
            _settings = settings;
            _mouthPosition = mouth.position;
            _facing = mouth.rotation;
            _body = GetComponent<Rigidbody>();
            _body.useGravity = false;
            _body.isKinematic = true;

            MeasureFood();
            ShowInFrontOfMouth();
        }

        /// <summary>
        /// 見せている間に、口からどれだけ進んだかを返します。
        /// </summary>
        /// <param name="progress">見せる秒数のうち、過ぎた割合です。0 から 1 です。</param>
        /// <returns>進む距離のうち、進んだ割合です。だんだん遅くなり、1 で止まります。</returns>
        internal static float EaseOutOfMouth(float progress)
        {
            float remaining = 1f - Mathf.Clamp01(progress);
            return 1f - remaining * remaining;
        }

        private void MeasureFood()
        {
            _fullScale = transform.localScale;
            Vector3 size = Vector3.zero;
            if (TryGetComponent(out BoxCollider box))
            {
                _boxCenter = box.center;
                Vector3 scaledSize = Vector3.Scale(box.size, _fullScale);
                size = new Vector3(Mathf.Abs(scaledSize.x), Mathf.Abs(scaledSize.y), Mathf.Abs(scaledSize.z));
            }

            float longestSide = Mathf.Max(size.x, size.y, size.z);
            _showScale = longestSide > _settings.MaxShowSize ? _settings.MaxShowSize / longestSide : 1f;

            // 動物は前後に長いので、そのままではお尻だけが見えます。長い辺を横に向けます。
            _sideTurnDegrees = size.z > size.x ? 90f : 0f;

            float width = Mathf.Max(size.x, size.z);
            float depth = Mathf.Min(size.x, size.z);
            float tiltDegrees = size.y < width * ThinRatio && size.y < depth ? ThinTiltDegrees : 0f;
            _tilt = Quaternion.AngleAxis(-tiltDegrees, Vector3.right);
            float tiltRadians = tiltDegrees * Mathf.Deg2Rad;
            _shownSize = new Vector2(width, size.y * Mathf.Cos(tiltRadians) + depth * Mathf.Sin(tiltRadians));
        }

        private void ShowInFrontOfMouth()
        {
            _elapsedSeconds += Time.deltaTime;
            float progress = Mathf.Clamp01(_elapsedSeconds / _settings.ShowSeconds);
            float eased = EaseOutOfMouth(progress);

            float growth = Mathf.SmoothStep(0f, 1f, progress / GrowPortion);
            ScaleFood(Mathf.Lerp(BirthScale, 1f, growth) * _showScale);

            float turnDegrees = _sideTurnDegrees - _settings.TurnDegrees * (1f - eased);
            Quaternion rotation = _facing * _tilt * Quaternion.AngleAxis(turnDegrees, Vector3.up);
            Vector3 center = _mouthPosition + _facing * Vector3.forward * (_settings.ShowDistance * eased);
            Vector3 position = center - rotation * Vector3.Scale(_boxCenter, transform.localScale);

            // 顔を近づけていると、見せる先に山や家があります。止めている間は当たらずに通り抜けるので、手前で飛ばします。
            Vector3 step = position - transform.position;
            bool isBlocked = _elapsedSeconds > Time.deltaTime
                && step.sqrMagnitude > 0f
                && _body.SweepTest(step.normalized, out _, step.magnitude, QueryTriggerInteraction.Ignore);
            if (!isBlocked)
            {
                transform.SetPositionAndRotation(position, rotation);
            }

            if (isBlocked || progress >= 1f)
            {
                ReleaseFood();
            }
        }

        private void ReleaseFood()
        {
            _phase = FlightPhase.Flying;
            _body.isKinematic = false;
            _body.interpolation = RigidbodyInterpolation.Interpolate;
            // 4 m/s では 1 回の計算で 8 cm 進み、薄い地面をすり抜けることがあります。
            _body.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
            OnReleased();
        }

        private void AccelerateAndFall()
        {
            float previousPortion = _acceleratedPortion;
            _acceleratedPortion = Mathf.Min(1f, previousPortion + Time.fixedDeltaTime / _settings.AccelerateSeconds);

            Vector3 launchDirection = _facing * Quaternion.AngleAxis(-_settings.LiftDegrees, Vector3.right) * Vector3.forward;
            float speedGain = _settings.LaunchSpeed * (_acceleratedPortion - previousPortion);
            _body.AddForce(launchDirection * speedGain, ForceMode.VelocityChange);
            _body.AddForce(Physics.gravity * (_settings.GravityScale * _acceleratedPortion), ForceMode.Acceleration);

            if (previousPortion < 1f)
            {
                ScaleFood(Mathf.Lerp(_showScale, 1f, _acceleratedPortion));
            }
        }

        private void LandWithoutSliding()
        {
            _phase = FlightPhase.Landed;
            ScaleFood(1f);

            Vector3 velocity = _body.linearVelocity;
            velocity.x *= _settings.LandingSlide;
            velocity.z *= _settings.LandingSlide;
            _body.linearVelocity = velocity;
            _body.useGravity = true;
            OnLanded();
        }

        private void OnReleased()
        {
            Released?.Invoke(this);
        }

        private void OnLanded()
        {
            Landed?.Invoke();
        }

        private void ScaleFood(float scale)
        {
            // 同じ大きさを入れ直すと、当たり判定が作り直されます。
            if (Mathf.Approximately(scale, _currentScale))
            {
                return;
            }

            _currentScale = scale;
            transform.localScale = _fullScale * scale;
        }
    }
}
