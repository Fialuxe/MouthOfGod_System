using System.Collections.Generic;
using UnityEngine;

namespace MouthOfGod.Village
{
    /// <summary>
    /// 村人の欲しい物を、頭のすぐ上に掲げた絵馬（<see cref="WishPlaque"/>）で見せます。村人の Prefab に付けます。
    /// </summary>
    /// <remarks>
    /// <para>
    /// 何を出すかは、村人（<see cref="VillagerMood"/>）が決めて呼びます。
    /// 絵があれば絵だけを、無ければ名前の文字を出します。
    /// </para>
    /// <para>
    /// 絵馬はシーンの直下に作ります。
    /// ミニチュアの台の拡大縮小を受けないようにするためです。
    /// 位置は毎フレーム頭の上に合わせ、カメラへ向けます。
    /// 近くの村人の絵馬と重なるときは、左右に分けます。
    /// </para>
    /// </remarks>
    public sealed class VillagerBubble : MonoBehaviour
    {
        const float RiseSeconds = 0.25f; // 背中から掲げるまでの時間
        const float ShiftSeconds = 0.2f; // 左右に分かれるときの、なめらかさ
        const int SpreadPasses = 8; // 4 人が並んでいても、押し合いが落ち着く回数
        const float BoardAspect = 0.9f; // 絵馬の高さ ÷ 幅。屋根と紐を含みます

        // いま絵馬を掲げている村人です。重なりは、全員の位置がそろってから決めます。
        static readonly List<VillagerBubble> Raised = new List<VillagerBubble>();
        static int _spreadFrame = -1;

        [Tooltip("見た目の設定です。Assets/Data/RequestBubbleSettings.asset をつなぎます。空だと絵馬を出せず、エラーを出します。")]
        [SerializeField] RequestBubbleSettings settings;

        [Tooltip("絵馬を出す位置です。空なら、VillagerMood の頭の上の印を使います。それも無ければ、この村人の位置です。")]
        [SerializeField] Transform anchor;

        WishPlaque _plaque;
        float _raisedAt;
        float _loweredAt = -1f; // 絵馬を下げ始めた時刻（Time.time）です。-1 は、まだ掲げています
        float _breakAt = -1f; // 絵馬が割れる時刻（Time.time）です。-1 は、割れません
        float _shift; // 見る人から見て右へずらしている長さ（m）です
        float _shiftTarget;
        float _shiftVelocity;
        Camera _camera;

        /// <summary>欲しい物を絵馬で出します。前の絵馬は消します。</summary>
        /// <param name="icon">欲しい物の絵です。<see langword="null"/> なら、<paramref name="label"/> の文字を出します。</param>
        /// <param name="label">絵が無いときに出す文字です。</param>
        public void Show(Texture2D icon, string label)
        {
            if (_breakAt >= 0f) SnapPlaque(); // 割れるのを待っている間に次の願いが出ても、失敗を見せます
            Hide();
            if (settings == null || settings.Plaque == null)
            {
                Debug.LogError($"[VillagerBubble] {name}: 見た目の設定（Settings）か、その中の絵馬（Plaque）が空なので、欲しい物を出せません。", this);
                return;
            }
            _plaque = Instantiate(settings.Plaque);
            _plaque.name = $"Wish ({name})";
            _plaque.Draw(icon, label);
            _raisedAt = Time.time;
            Raised.Add(this);
            _spreadFrame = -1;
            Spread();
            _shift = _shiftTarget; // 出た瞬間から、分かれた位置に出します
            LateUpdate();
        }

        /// <summary>
        /// 欲しい物が終わったことを見せます。
        /// 掲げたときの逆の動きで、村人の背中へ下げて消します。
        /// </summary>
        /// <param name="resolved">届いたら <see langword="true"/> です。届かなかったら <see langword="false"/> で、暗くしてから下げます。</param>
        /// <remarks>絵馬が出ていなければ、何もしません。</remarks>
        public void Close(bool resolved)
        {
            if (_plaque == null || _loweredAt >= 0f || _breakAt >= 0f) return;
            if (!resolved) _plaque.Darken();
            _loweredAt = Time.time;
        }

        /// <summary>願いが叶わなかったことを見せます。絵馬が 2 つに割れて地面に落ち、しばらく残って消えます。</summary>
        /// <remarks>
        /// 絵馬が出ていないか、もう下げ始めていれば、何もしません。
        /// 秒数と音は <see cref="DeliveryReactions"/> で決めます。無いときは、<see cref="Close"/> と同じ動きにします。
        /// </remarks>
        public void BreakPlaque()
        {
            if (_plaque == null || _loweredAt >= 0f || _breakAt >= 0f)
            {
                return;
            }

            DeliveryFx fx = DeliveryFx.Of(this);
            if (fx == null || fx.Reactions == null)
            {
                Close(resolved: false);
                return;
            }
            _breakAt = Time.time + fx.Reactions.PlaqueBreakDelaySeconds;
        }

        /// <summary>絵馬を、すぐ消します。</summary>
        public void Hide()
        {
            Raised.Remove(this);
            if (_plaque != null) Destroy(_plaque.gameObject);
            _plaque = null;
            _loweredAt = -1f;
            _breakAt = -1f;
            _shift = _shiftTarget = _shiftVelocity = 0f;
        }

        void LateUpdate()
        {
            if (_plaque == null) return;
            if (_breakAt >= 0f && Time.time >= _breakAt)
            {
                SnapPlaque();
                if (_plaque == null)
                {
                    return;
                }
            }
            float lowered = _loweredAt < 0f ? 0f : (Time.time - _loweredAt) / Mathf.Max(settings.LowerSeconds, 1e-4f);
            if (lowered >= 1f)
            {
                Hide();
                return;
            }
            Spread();
            _shift = Mathf.SmoothDamp(_shift, _shiftTarget, ref _shiftVelocity, ShiftSeconds);

            // 設定は毎フレーム読むので、Play 中に直しても効きます。
            float rise = Mathf.SmoothStep(0f, 1f, (Time.time - _raisedAt) / RiseSeconds) * Mathf.SmoothStep(1f, 0f, lowered);
            Transform board = _plaque.transform;
            board.localScale = Vector3.one * (settings.Width * Mathf.Lerp(0.15f, 1f, rise));
            Vector3 head = Anchor.position;
            board.position = head + Vector3.up * (settings.Height * rise);
            Camera viewer = Viewer;
            if (viewer == null) return;

            board.position += RightFrom(viewer) * _shift;
            Vector3 toViewer = viewer.transform.position - board.position;
            if (toViewer.sqrMagnitude > 1e-6f) board.rotation = Quaternion.LookRotation(toViewer, Vector3.up);
            // 棒は背中側に立てます。頭や体の手前を横切らないようにするためです。
            toViewer.y = 0f;
            _plaque.PlantStick(head - toViewer.normalized * settings.StickBack - Vector3.up * settings.StickDown);
        }

        // 割れた絵馬は手放します。村人が次の願いを出しても、落ちて消えるまで見せるためです。
        void SnapPlaque()
        {
            _breakAt = -1f;
            DeliveryFx fx = DeliveryFx.Of(this);
            if (fx == null || fx.Reactions == null || !_plaque.BreakAndFall(fx.Reactions, transform.position.y))
            {
                Close(resolved: false);
                return;
            }

            fx.PlaySound(fx.Reactions.PlaqueBreakSound, fx.Reactions.PlaqueBreakVolume);
            _plaque = null;
            Hide();
        }

        void OnDisable() => Hide();

        Camera Viewer => _camera != null ? _camera : _camera = Camera.main;

        Transform Anchor
        {
            get
            {
                if (anchor != null) return anchor;
                var mood = GetComponent<VillagerMood>();
                return mood != null && mood.WorryMark != null ? mood.WorryMark.transform : transform;
            }
        }

        // この村人を見る視線に対して、水平に右の向きです。
        // カメラの右を使うと、画面の端に写る村人の絵馬を分けきれません。
        Vector3 RightFrom(Camera viewer)
            => Vector3.Cross(Vector3.up, Anchor.position - viewer.transform.position).normalized;

        // 1 フレームに 1 回だけ、全員のずらす長さを決めます。
        // 上へ逃がすと頭から離れてしまうので、左右にだけ分けます。
        void Spread()
        {
            Camera viewer = Viewer;
            if (viewer == null || _spreadFrame == Time.frameCount) return;
            _spreadFrame = Time.frameCount;

            Vector3 up = viewer.transform.up;
            Raised.RemoveAll(bubble => bubble._plaque == null); // シーンごと消えた絵馬は、押し合いに入れません
            foreach (VillagerBubble bubble in Raised) bubble._shiftTarget = 0f;
            for (int pass = 0; pass < SpreadPasses; pass++)
            for (int i = 0; i < Raised.Count; i++)
            for (int j = i + 1; j < Raised.Count; j++)
            {
                VillagerBubble a = Raised[i];
                VillagerBubble b = Raised[j];
                Vector3 between = b.Anchor.position - a.Anchor.position;
                float width = settings.Width;
                // 離れた村人は、手前と奥の重なりとして自然に見えるので、動かしません。
                if (between.magnitude > width * 2f) continue;
                float apartUp = Mathf.Abs(Vector3.Dot(between, up)) / (width * BoardAspect);
                if (apartUp >= 1f) continue;
                float baseRight = Vector3.Dot(between, (a.RightFrom(viewer) + b.RightFrom(viewer)).normalized);
                float side = baseRight >= 0f ? 1f : -1f;
                float gap = (baseRight + b._shiftTarget - a._shiftTarget) * side;
                float missing = width * settings.Spacing - gap;
                if (missing <= 0f) continue;
                // 上下に離れていくと、少しずつ元の位置へ戻します。急に動かさないためです。
                float push = missing * Mathf.Clamp01((1f - apartUp) * 8f) * 0.5f * side;
                a._shiftTarget = Mathf.Clamp(a._shiftTarget - push, -settings.MaxShift, settings.MaxShift);
                b._shiftTarget = Mathf.Clamp(b._shiftTarget + push, -settings.MaxShift, settings.MaxShift);
            }
        }
    }
}
