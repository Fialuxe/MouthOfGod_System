using MouthOfGod.Miko;
using MouthOfGod.Tutorial;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>プロローグ（シナリオブック S1）です。導入の動画を流し、体験者に立ってもらい、巫女が名乗ります。</summary>
    /// <remarks>名乗りは、チュートリアルの前に済ませます。知らない相手に、いきなり操作を頼まれたと感じさせないためです。</remarks>
    public sealed class Prologue : Chapter
    {
        [Tooltip("導入の動画を流す画面です。空なら、動画を飛ばして巫女のセリフから始めます。")]
        [SerializeField] VideoScreen screen;

        [Header("声（空なら字幕だけ）")]
        [SerializeField] AudioClip standUpVoice;
        [SerializeField] AudioClip introduceVoice;
        [SerializeField] AudioClip teachVoice;

        protected internal override bool OpensCurtainItself => screen != null && screen.HasVideo;

        protected override async Awaitable Run()
        {
            await Video.Play(screen);
            await Miko.Say("Please stand up and follow the booth staff.", standUpVoice);
            await Wait.Seconds(2f);
            await Miko.Say("Welcome, our god. I am the village shrine maiden.", introduceVoice, MikoExpression.Happy);
            await Miko.Say("I will teach you to use your power.", teachVoice);
        }
    }
}
