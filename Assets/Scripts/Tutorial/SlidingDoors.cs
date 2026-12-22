using System.Threading;
using UnityEngine;

namespace MouthOfGod.Tutorial
{
    /// <summary>
    /// 左右に開く戸です。
    /// チュートリアルの終わりに開けて本編へ出ることを見せ、体験の最後に閉めて終わりを見せます。
    /// </summary>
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

        [Tooltip("体験の最後に、開いた外の景色を見せてから閉め始めるまでの秒数です。")]
        [SerializeField, Min(0f)] float holdOpenSeconds = 0.8f;

        [Tooltip("体験の最後に、閉まりきるまでの秒数です。短くすると、目の前で物が急に動いて驚かせます。")]
        [SerializeField, Min(0.01f)] float closeSeconds = 2.4f;

        [Tooltip("戸が動く間に鳴らす音です。空なら鳴らしません。")]
        [SerializeField] AudioSource sound;

        Vector3 _leftHome;
        Vector3 _rightHome;
        bool _ready;

        /// <summary>戸を開け、見せる秒数が過ぎるまで待ちます。</summary>
        public async Awaitable Open(CancellationToken token)
        {
            await Slide(0f, 1f, openSeconds, token);
            if (holdSeconds > 0f) await Awaitable.WaitForSecondsAsync(holdSeconds, token);
        }

        /// <summary>開いた景色を少し見せてから戸を閉め、閉まりきるまで待ちます。</summary>
        public async Awaitable Close(CancellationToken token)
        {
            OpenNow();
            if (holdOpenSeconds > 0f) await Awaitable.WaitForSecondsAsync(holdOpenSeconds, token);
            await Slide(1f, 0f, closeSeconds, token);
        }

        /// <summary>戸をすぐ開けます。霞の中で、閉める前の形にするときに使います。</summary>
        public void OpenNow()
        {
            Remember();
            Place(1f);
        }

        /// <summary>戸をすぐ閉じます。</summary>
        public void CloseNow()
        {
            Remember();
            Place(0f);
        }

        async Awaitable Slide(float from, float to, float seconds, CancellationToken token)
        {
            Remember();
            if (sound != null) sound.Play();
            for (float time = 0f; time < seconds; time += Time.deltaTime)
            {
                Place(Mathf.Lerp(from, to, Mathf.SmoothStep(0f, 1f, time / seconds)));
                await Awaitable.NextFrameAsync(token);
            }
            Place(to);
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

        [ContextMenu("Close")]
        void CloseFromMenu() => _ = Close(destroyCancellationToken);
    }
}
