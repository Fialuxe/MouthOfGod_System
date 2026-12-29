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

        // 割れた板の動きです。長さは、絵馬の幅を 1 とします。
        static readonly Vector2 HalfCenter = new Vector2(0.27f, 0.36f); // 板の原点から、割れた板の真ん中まで
        const float CrackSeconds = 0.1f; // 割れ目が開くまでの時間
        const float VanishSeconds = 0.3f; // 地面に残った板が、小さくなって消えるまでの時間
        const float CrackGap = 0.035f;
        const float CrackDegrees = 6f;
        const float LandingSpread = 0.4f; // 落ちる間に、外側へ離れる長さ
        const float LandingDegrees = 24f;
        const float LandingClearance = 0.09f; // 地面のでこぼこに埋もれない高さ

        static readonly int PictureId = Shader.PropertyToID("_Picture");
        static readonly int PicturePlaceId = Shader.PropertyToID("_PicturePlace");
        static readonly int DimId = Shader.PropertyToID("_Dim");

        [Tooltip("絵馬の板です。")]
        [SerializeField] MeshRenderer board;
        [Tooltip("絵馬を支える棒です。長さと向きは、村人の背中に合わせて毎フレーム変わります。")]
        [SerializeField] Transform stick;
        [Tooltip("絵が無いときに、名前を出す文字です。")]
        [SerializeField] TextMesh label;
        [Tooltip("割れたあとの、見る人から見て左の板です。原点と大きさは、割れる前の板と同じにします。")]
        [SerializeField] MeshRenderer brokenLeft;
        [Tooltip("割れたあとの、見る人から見て右の板です。原点と大きさは、割れる前の板と同じにします。")]
        [SerializeField] MeshRenderer brokenRight;
        [Tooltip("絵を描く範囲の中心です。絵馬の幅を 1 とします。原点は、板の下の辺の真ん中です。")]
        [SerializeField] Vector2 pictureCenter = new Vector2(0f, 0.32f);
        [Tooltip("絵を描く範囲の、幅と高さです。絵馬の幅を 1 とします。絵は形を変えずに、この中に収めます。")]
        [SerializeField] Vector2 pictureArea = new Vector2(0.78f, 0.56f);

        MaterialPropertyBlock _block;
        DeliveryReactions _breakSettings; // 割れたあとだけ入ります
        float _brokenAt;
        float _groundHeight;
        float _intactScale;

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

        /// <summary>板を 2 つに割り、地面へ落とし、しばらく残してから、この物を消します。</summary>
        /// <param name="reactions">止まる・落ちる・残る秒数です。消えるまで参照を持ち続けます。</param>
        /// <param name="groundHeight">地面の高さです。ワールド座標の Y（m）です。</param>
        /// <returns>割れた板が Prefab に入っていないときは、何もせず <see langword="false"/> を返します。</returns>
        /// <remarks>
        /// 呼んだあとは、呼んだ側で動かしたり消したりしません。
        /// 頭にもカメラにも付いて行かないので、倒れる村人や首の動きにつられて板が動きません。
        /// </remarks>
        public bool BreakAndFall(DeliveryReactions reactions, float groundHeight)
        {
            if (brokenLeft == null || brokenRight == null)
            {
                return false;
            }

            _breakSettings = reactions;
            _brokenAt = Time.time;
            _groundHeight = groundHeight;
            _intactScale = transform.localScale.x;
            board.gameObject.SetActive(false);
            stick.gameObject.SetActive(false);
            label.gameObject.SetActive(false);
            ShowBrokenHalf(brokenLeft);
            ShowBrokenHalf(brokenRight);
            return true;
        }

        void LateUpdate()
        {
            if (_breakSettings == null)
            {
                return;
            }

            float sinceBreak = Time.time - _brokenAt;
            float sinceFall = sinceBreak - _breakSettings.PlaqueHoldSeconds;
            float sinceRestEnd = sinceFall - _breakSettings.PlaqueFallSeconds - _breakSettings.PlaqueRestSeconds;
            if (sinceRestEnd >= VanishSeconds)
            {
                Destroy(gameObject);
                return;
            }

            float remaining = 1f - Mathf.Clamp01(sinceRestEnd / VanishSeconds);
            transform.localScale = Vector3.one * (_intactScale * Mathf.Max(remaining, 0.001f));

            // 板の表は +Z を向くので、見る人の左は +X です。
            float opened = Mathf.SmoothStep(0f, 1f, sinceBreak / CrackSeconds);
            float fallen = Mathf.Clamp01(sinceFall / _breakSettings.PlaqueFallSeconds);
            PoseBrokenHalf(brokenLeft.transform, outward: 1f, opened, fallen);
            PoseBrokenHalf(brokenRight.transform, outward: -1f, opened, fallen);
        }

        void ShowBrokenHalf(MeshRenderer half)
        {
            half.gameObject.SetActive(true);
            if (_block != null)
            {
                half.SetPropertyBlock(_block);
            }
        }

        void PoseBrokenHalf(Transform half, float outward, float opened, float fallen)
        {
            float width = transform.lossyScale.x;
            var center = new Vector3(outward * HalfCenter.x, HalfCenter.y, 0f);

            Vector3 airCenter = transform.TransformPoint(center + Vector3.right * (outward * CrackGap * opened));
            Quaternion airRotation = transform.rotation * Quaternion.Euler(0f, 0f, -outward * CrackDegrees * opened);

            // 絵を上にして寝かせます。俯瞰のカメラから、割れた絵が見えるようにするためです。
            Vector3 awayFromViewer = -transform.forward;
            awayFromViewer.y = 0f;
            if (awayFromViewer.sqrMagnitude < 1e-6f)
            {
                awayFromViewer = transform.up;
                awayFromViewer.y = 0f;
            }
            Vector3 landedCenter = airCenter + transform.right * (outward * LandingSpread * width);
            landedCenter.y = _groundHeight + LandingClearance * width;
            Quaternion landedRotation = Quaternion.LookRotation(Vector3.up, awayFromViewer)
                * Quaternion.Euler(0f, 0f, -outward * LandingDegrees);

            Vector3 heldCenter = Vector3.Lerp(airCenter, landedCenter, fallen);
            heldCenter.y = Mathf.Lerp(airCenter.y, landedCenter.y, fallen * fallen); // 重さで速くなるように落とします
            Quaternion rotation = Quaternion.Slerp(airRotation, landedRotation, Mathf.SmoothStep(0f, 1f, fallen));
            half.SetPositionAndRotation(heldCenter - rotation * (center * width), rotation);
        }
    }
}
