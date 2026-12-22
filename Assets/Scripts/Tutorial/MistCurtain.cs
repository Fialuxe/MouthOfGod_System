using System.Threading;
using UnityEngine;

namespace MouthOfGod.Tutorial
{
    /// <summary>
    /// 体験者の頭を霞で包みます。導入の動画・部屋・本編が入れ替わる所を隠します。
    /// </summary>
    /// <remarks>
    /// 頭に付いて動くので、首を振っても隙間は見えません。外から撮るカメラには写りません。
    /// </remarks>
    public sealed class MistCurtain : MonoBehaviour
    {
        static readonly int AmountId = Shader.PropertyToID("_Amount");

        [Tooltip("霞の球です。")]
        [SerializeField] Renderer mist;

        [Tooltip("霞が閉じきるまでの秒数です。")]
        [SerializeField, Min(0.01f)] float closeSeconds = 1.1f;

        [Tooltip("霞が晴れきるまでの秒数です。")]
        [SerializeField, Min(0.01f)] float openSeconds = 1.8f;

        MaterialPropertyBlock _block;
        float _amount;

        /// <summary>霞が少しでも出ているとき <see langword="true"/> です。</summary>
        public bool IsCovering => _amount > 0f;

        /// <summary>霞で包み、何も見えなくなるまで待ちます。</summary>
        public Awaitable Close(CancellationToken token) => MoveTo(1f, closeSeconds, token);

        /// <summary>霞を晴らし、すべて見えるまで待ちます。</summary>
        public Awaitable Open(CancellationToken token) => MoveTo(0f, openSeconds, token);

        /// <summary>待たずに、霞で包みきります。起動した直後と、次の体験者を待つ間に使います。</summary>
        public void CloseNow() => Set(1f);

        async Awaitable MoveTo(float goal, float seconds, CancellationToken token)
        {
            while (!Mathf.Approximately(_amount, goal))
            {
                // 切り替えた直後は 1 フレームが長くなるので、一気に晴れないよう上限を付けます。
                Set(Mathf.MoveTowards(_amount, goal, Mathf.Min(Time.deltaTime, 0.05f) / seconds));
                await Awaitable.NextFrameAsync(token);
            }
        }

        void Set(float amount)
        {
            _amount = amount;
            _block ??= new MaterialPropertyBlock();
            _block.SetFloat(AmountId, amount);
            mist.SetPropertyBlock(_block);
            mist.enabled = amount > 0f;
        }

        void LateUpdate()
        {
            Camera head = Camera.main;
            if (head != null) transform.position = head.transform.position;
        }
    }
}
