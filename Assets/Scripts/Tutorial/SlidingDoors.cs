using System.Threading;
using UnityEngine;

namespace MouthOfGod.Tutorial
{
    /// <summary>左右に開く戸です。チュートリアルの終わりに開けて、本編へ出ることを見せます。</summary>
    public sealed class SlidingDoors : MonoBehaviour
    {
        [Tooltip("左の戸です。")]
        [SerializeField] Transform left;

        [Tooltip("右の戸です。")]
        [SerializeField] Transform right;

        [Tooltip("片方の戸が動く距離です。単位はメートルです。")]
        [SerializeField, Min(0f)] float slideMeters = 1.9f;

        [Tooltip("開ききるまでの秒数です。撮影で長く見せたいときは、大きくします。")]
        [SerializeField, Min(0.01f)] float openSeconds = 2.4f;

        [Tooltip("開ききってから、次へ進むまで見せる秒数です。")]
        [SerializeField, Min(0f)] float holdSeconds = 1.2f;

        [Tooltip("戸が動く間に鳴らす音です。空なら鳴らしません。")]
        [SerializeField] AudioSource sound;

        Vector3 _leftHome;
        Vector3 _rightHome;
        bool _ready;

        /// <summary>戸を開け、見せる秒数が過ぎるまで待ちます。</summary>
        public async Awaitable Open(CancellationToken token)
        {
            Remember();
            if (sound != null) sound.Play();
            for (float time = 0f; time < openSeconds; time += Time.deltaTime)
            {
                Place(Mathf.SmoothStep(0f, 1f, time / openSeconds));
                await Awaitable.NextFrameAsync(token);
            }
            Place(1f);
            if (holdSeconds > 0f) await Awaitable.WaitForSecondsAsync(holdSeconds, token);
        }

        /// <summary>戸をすぐ閉じます。</summary>
        public void CloseNow()
        {
            Remember();
            Place(0f);
        }

        void Remember()
        {
            if (_ready) return;
            _leftHome = left.localPosition;
            _rightHome = right.localPosition;
            _ready = true;
        }

        void Place(float open)
        {
            left.localPosition = _leftHome + Vector3.left * (slideMeters * open);
            right.localPosition = _rightHome + Vector3.right * (slideMeters * open);
        }

        [ContextMenu("Open")]
        void OpenFromMenu() => _ = Open(destroyCancellationToken);
    }
}
