using UnityEngine;

namespace MouthOfGod.Village
{
    /// <summary>
    /// 村人が掲げる絵馬の見た目です。欲しい物の絵を描きます。
    /// </summary>
    /// <remarks>
    /// Assets/Prefabs/Village/WishPlaque/WishPlaque.prefab に付いています。
    /// 出す・消す・置く場所は、<see cref="VillagerBubble"/> が決めます。
    /// </remarks>
    public sealed class WishPlaque : MonoBehaviour
    {
        const float StickThickness = 0.022f; // 絵馬の幅を 1 としたときの、棒の太さ

        static readonly int PictureId = Shader.PropertyToID("_Picture");
        static readonly int PicturePlaceId = Shader.PropertyToID("_PicturePlace");
        static readonly int DimId = Shader.PropertyToID("_Dim");

        [Tooltip("絵馬の板です。")]
        [SerializeField] MeshRenderer board;
        [Tooltip("絵馬を支える棒です。長さと向きは、村人の背中に合わせて毎フレーム変わります。")]
        [SerializeField] Transform stick;
        [Tooltip("絵が無いときに、名前を出す文字です。")]
        [SerializeField] TextMesh label;
        [Tooltip("絵を描く範囲の中心です。絵馬の幅を 1 とします。原点は、板の下の辺の真ん中です。")]
        [SerializeField] Vector2 pictureCenter = new Vector2(0f, 0.32f);
        [Tooltip("絵を描く範囲の、幅と高さです。絵馬の幅を 1 とします。絵は形を変えずに、この中に収めます。")]
        [SerializeField] Vector2 pictureArea = new Vector2(0.78f, 0.56f);

        MaterialPropertyBlock _block;

        /// <summary>欲しい物を描きます。</summary>
        /// <param name="icon">欲しい物の絵です。<see langword="null"/> なら、<paramref name="text"/> を出します。</param>
        /// <param name="text">絵が無いときに出す文字です。</param>
        public void Draw(Texture2D icon, string text)
        {
            _block ??= new MaterialPropertyBlock();
            label.gameObject.SetActive(icon == null);
            if (icon == null)
            {
                label.text = text;
                return;
            }
            float scale = Mathf.Min(pictureArea.x / icon.width, pictureArea.y / icon.height) * 0.5f;
            _block.SetTexture(PictureId, icon);
            _block.SetVector(PicturePlaceId, new Vector4(pictureCenter.x, pictureCenter.y, icon.width * scale, icon.height * scale));
            board.SetPropertyBlock(_block);
        }

        /// <summary>絵馬を暗くします。届かないまま終わったことを見せるのに使います。</summary>
        public void Darken()
        {
            _block ??= new MaterialPropertyBlock();
            _block.SetFloat(DimId, 1f);
            board.SetPropertyBlock(_block);
        }

        /// <summary>棒の下の端を、指定した位置に合わせます。</summary>
        /// <param name="foot">棒の下の端の位置（ワールド）です。</param>
        public void PlantStick(Vector3 foot)
        {
            Vector3 toBoard = transform.position - foot;
            float length = toBoard.magnitude;
            stick.gameObject.SetActive(length > 1e-3f);
            if (length <= 1e-3f) return;
            float width = transform.lossyScale.x;
            stick.SetPositionAndRotation(foot, Quaternion.FromToRotation(Vector3.up, toBoard));
            // 板の裏まで差し込んで、板との間が空かないようにします。
            stick.localScale = new Vector3(StickThickness, length / width + 0.03f, StickThickness);
        }
    }
}
