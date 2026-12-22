using MouthOfGod.Tutorial;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>動画の画面への入口です。</summary>
    public static class Video
    {
        /// <summary>画面の動画を流し、終わるまで待ちます。</summary>
        /// <param name="screen">流す画面です。<see langword="null"/> か動画が無ければ、警告を出してすぐ戻ります。</param>
        /// <remarks>
        /// 霞に包まれている間に画面を出し、霞を晴らして見せます。終わったら霞で包んでから画面を片付け、部屋を見せます。
        /// 場面が飛ばされたら、動画も止めます。
        /// </remarks>
        public static async Awaitable Play(VideoScreen screen)
        {
            if (screen == null || !screen.HasVideo)
            {
                Debug.LogWarning("[Flow.Video] 動画の画面か動画が無いので、流さずに進みます。");
                return;
            }
            await Wait.Until(() => !screen.IsBusy); // やり直した直後は、前の動画がまだ消えている途中です。
            MistCurtain curtain = TutorialHandler.Curtain;
            screen.Play(behindCurtain: curtain != null);
            try
            {
                await Wait.Until(() => screen.IsFullyShown || !screen.IsBusy);
                if (curtain != null) await curtain.Open(TutorialHandler.Token);
                await Wait.Until(() => screen.IsHoldingLastFrame || !screen.IsBusy);
                if (curtain != null && screen.IsBusy) await curtain.Close(TutorialHandler.Token);
            }
            finally { if (screen.IsBusy) screen.Skip(); }
            await Wait.Until(() => !screen.IsBusy);
            if (curtain != null) await curtain.Open(TutorialHandler.Token);
        }
    }
}
