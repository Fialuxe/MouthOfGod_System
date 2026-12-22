using UnityEngine;

namespace MouthOfGod.Food
{
    /// <summary>
    /// 食べ物が口から出て飛んでいく動きの設定です。
    /// </summary>
    /// <remarks>
    /// <para>
    /// アセットは Assets/Data/FoodLaunchSettings.asset の 1 つだけです。
    /// <see cref="FoodSpawner"/> がつなぎ、Quest と PC のリグの両方で使います。
    /// </para>
    /// <para>
    /// Play 中に直すと、次に生まれる食べ物から効きます。Play を止めても値は残ります。
    /// 雲と音は、ここの秒数に合わせて動きます。演出の側で秒数を合わせ直す必要はありません。
    /// </para>
    /// </remarks>
    [CreateAssetMenu(fileName = "FoodLaunchSettings", menuName = "MouthOfGod/Food/Food Launch Settings")]
    public sealed class FoodLaunchSettings : ScriptableObject
    {
        [Header("0. フォークを口から抜くのを待つ")]
        [SerializeField]
        [Tooltip("オンなら、決定してもすぐには生まず、フォークを口から抜いたときに飛び出させます。オフなら、決定したときに飛び出させます。")]
        private bool _waitsForPullOut = true;

        [SerializeField]
        [Range(0.5f, 6f)]
        [Tooltip("決定してから、フォークを抜かなくても飛び出させるまでの秒数です。抜くのに気づかない人や、フォークの位置を見失ったときのためです。短くすると、抜く前に飛び出しやすくなります。")]
        private float _maxHoldSeconds = 3f;

        [Header("1. 口から出して見せる")]
        [SerializeField]
        [Range(0.2f, 2f)]
        [Tooltip("口から出てから、飛び始めるまでの秒数です。長くすると、何が出たかが分かりやすくなります。")]
        private float _showSeconds = 0.7f;

        [SerializeField]
        [Range(0.1f, 0.6f)]
        [Tooltip("見せる間に、口から前へ進む距離（m）です。0.35 で、目から約 0.44 m の所に止まります。")]
        private float _showDistance = 0.35f;

        [SerializeField]
        [Range(0.05f, 0.3f)]
        [Tooltip("見せる間の、食べ物のいちばん長い辺の上限（m）です。これより大きい食べ物だけを縮め、飛びながら元の大きさに戻します。大きくすると、狙う先が隠れやすくなります。")]
        private float _maxShowSize = 0.14f;

        [SerializeField]
        [Range(0f, 360f)]
        [Tooltip("見せる間に回る角度（度）です。最後は、長い辺が横を向きます。")]
        private float _turnDegrees = 75f;

        [Header("2. 加速して飛ばす")]
        [SerializeField]
        [Range(1f, 10f)]
        [Tooltip("加速したあとの速さ（m/s）です。大きくすると遠くへ飛びますが、飛んでいる姿が見える時間は短くなります。")]
        private float _launchSpeed = 4f;

        [SerializeField]
        [Range(0.05f, 0.6f)]
        [Tooltip("止まった所から Launch Speed まで上がる秒数です。重力も、この秒数で 0 から増えます。息の音は、この秒数でいちばん大きくなります。")]
        private float _accelerateSeconds = 0.2f;

        [SerializeField]
        [Range(0f, 1f)]
        [Tooltip("飛んでいる間の重力の倍率です。1 で本来の重力です。大きくすると、見ている所より手前に落ちます。着地すると 1 に戻ります。")]
        private float _gravityScale = 0.2f;

        [SerializeField]
        [Range(0f, 30f)]
        [Tooltip("顔の向きより上へ向けて飛ばす角度（度）です。口が目より低い分と、重力で落ちる分を補います。手前に落ちるときに増やします。")]
        private float _liftDegrees = 8f;

        [Header("3. 着地")]
        [SerializeField]
        [Range(0f, 1f)]
        [Tooltip("着地したときに残す、横の速さの割合です。大きくすると、落ちた所から滑って離れます。届いたかは、滑ったあとの位置で決まります。")]
        private float _landingSlide = 0.25f;

        /// <summary>フォークを口から抜くまで、食べ物を生まずに待つなら <see langword="true"/> です。</summary>
        public bool WaitsForPullOut => _waitsForPullOut;

        /// <summary>フォークを抜かなくても、決定からこの秒数で食べ物を生みます。</summary>
        public float MaxHoldSeconds => _maxHoldSeconds;

        /// <summary>口から出てから、飛び始めるまでの秒数です。</summary>
        public float ShowSeconds => _showSeconds;

        /// <summary>見せる間に、口から前へ進む距離（m）です。</summary>
        public float ShowDistance => _showDistance;

        /// <summary>見せる間の、食べ物のいちばん長い辺の上限（m）です。</summary>
        public float MaxShowSize => _maxShowSize;

        /// <summary>見せる間に回る角度（度）です。</summary>
        public float TurnDegrees => _turnDegrees;

        /// <summary>加速したあとの速さ（m/s）です。</summary>
        public float LaunchSpeed => _launchSpeed;

        /// <summary>止まった所から <see cref="LaunchSpeed"/> まで上がる秒数です。</summary>
        public float AccelerateSeconds => _accelerateSeconds;

        /// <summary>飛んでいる間の重力の倍率です。</summary>
        public float GravityScale => _gravityScale;

        /// <summary>顔の向きより上へ向けて飛ばす角度（度）です。</summary>
        public float LiftDegrees => _liftDegrees;

        /// <summary>着地したときに残す、横の速さの割合です。</summary>
        public float LandingSlide => _landingSlide;
    }
}
