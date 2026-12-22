using TMPro;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>エンディングです。助かった村の前で、届けた数を伝え、巫女がお礼を言います。</summary>
    /// <remarks>
    /// セリフは仮です。#357 で確定します。
    /// ヘッドセットを外す案内は、このあとの <see cref="Farewell"/> が出します。
    /// 結果の文字は、そこへ移る霞の中で消えます。
    /// </remarks>
    public sealed class Ending : Chapter
    {
        [Tooltip("結果を出す文字です。空なら、巫女が言うだけです。")]
        [SerializeField] TMP_Text resultText;

        [Tooltip("最終の点数を出す表示です。本編と同じ物を入れます。空なら出しません。")]
        [SerializeField] ScoreBoard scoreBoard;

        [Header("声（空なら字幕だけ）")]
        [SerializeField] AudioClip thanksVoice;

        protected override async Awaitable Run()
        {
            int answered = MainGame.Answered;
            string result = answered == 1 ? "You answered 1 wish." : $"You answered {answered} wishes.";
            if (resultText != null)
            {
                resultText.text = result;
                resultText.gameObject.SetActive(true);
            }

            if (scoreBoard == null) scoreBoard = FindFirstObjectByType<ScoreBoard>();
            if (scoreBoard != null) scoreBoard.ShowFinalScore(MainGame.Score, answered, BannerFor(MainGame.End));

            Miko.Follow();
            await Miko.Say(result);
            await Miko.Say("Thank you, our god. The villagers will remember this day.", thanksVoice);
        }

        static string BannerFor(MainGame.EndKind end) => end switch
        {
            MainGame.EndKind.TimeUp => "TIME UP!",
            MainGame.EndKind.AllAnswered => "ALL ANSWERED!",
            _ => "FINISHED!",
        };

        protected internal override void OnRestart()
        {
            if (resultText != null) resultText.gameObject.SetActive(false);
            if (scoreBoard != null) scoreBoard.HideAndClear();
        }
    }
}
