using UnityEngine;

namespace MouthOfGod.Village
{
    /// <summary>
    /// 村人が掲げる絵馬（<see cref="VillagerBubble"/>）の見た目の設定です。
    /// </summary>
    /// <remarks>
    /// <para>
    /// アセットは Assets/Data/RequestBubbleSettings.asset の 1 つだけです。
    /// 各村人の <see cref="VillagerBubble"/> がつなぎます。
    /// </para>
    /// <para>
    /// Project でアセットを選び、Inspector で値を直します。
    /// Play 中に直しても、すぐ絵馬に効きます。Play を止めても値は残ります。
    /// 変更はアセットのファイルの差分として残るので、誰が直しても PR で見えます。
    /// </para>
    /// </remarks>
    [CreateAssetMenu(fileName = "RequestBubbleSettings", menuName = "MouthOfGod/Village/Request Bubble Settings")]
    public sealed class RequestBubbleSettings : ScriptableObject
    {
        [Tooltip("絵馬の Prefab です。Assets/Prefabs/Village/WishPlaque/WishPlaque.prefab をつなぎます。空だと、欲しい物を出せません。")]
        [SerializeField] WishPlaque _plaque;

        [Tooltip("絵馬の板の幅（m）です。村人の背丈は 0.08〜0.11 m です。")]
        [SerializeField, Min(0.001f)] float _width = 0.09f;

        [Tooltip("村人の頭の目印（Anchor）から、絵馬の下の辺までの高さ（m）です。目印は、頭の先のおよそ 0.015 m 下にあります。")]
        [SerializeField] float _height = 0.045f;

        [Tooltip("近くの絵馬どうしの間隔です。板の幅を 1 とします。1 でちょうど触れ合い、大きくすると隙間が空きます。")]
        [SerializeField, Min(0f)] float _spacing = 1.12f;

        [Tooltip("重なりを避けて、左右にずらしてよい長さの上限（m）です。大きくすると、だれの絵馬か分かりにくくなります。0 で、ずらしません。")]
        [SerializeField, Min(0f)] float _maxShift = 0.06f;

        [Tooltip("棒の下の端を、頭の目印から下げる長さ（m）です。")]
        [SerializeField, Min(0f)] float _stickDown = 0.04f;

        [Tooltip("棒の下の端を、村人の背中側（カメラと反対側）へずらす長さ（m）です。小さくすると、棒が体の前に出ます。")]
        [SerializeField, Min(0f)] float _stickBack = 0.018f;

        [Tooltip("終わった絵馬を、下げて消すまでの秒数です。0 ですぐ消えます。")]
        [SerializeField, Min(0f)] float _lowerSeconds = 0.4f;

        public WishPlaque Plaque => _plaque;
        public float Width => _width;
        public float Height => _height;
        public float Spacing => _spacing;
        public float MaxShift => _maxShift;
        public float StickDown => _stickDown;
        public float StickBack => _stickBack;
        public float LowerSeconds => _lowerSeconds;
    }
}
