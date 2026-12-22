using MouthOfGod.Miko;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>プロローグ（シナリオブック S1）の終わりです。体験者に立ってもらい、巫女が名乗ります。</summary>
    /// <remarks>
    /// <para>名乗りは、チュートリアルの前に済ませます。知らない相手に、いきなり操作を頼まれたと感じさせないためです。</para>
    /// <para>動画（<see cref="Prologue"/>）と場面を分けています。動画を飛ばしても、名乗りは流れるようにするためです。</para>
    /// </remarks>
    public sealed class Introduction : Chapter
    {
        [Header("声（空なら字幕だけ）")]
        [SerializeField] AudioClip standUpVoice;
        [SerializeField] AudioClip introduceVoice;
        [SerializeField] AudioClip teachVoice;

        protected override async Awaitable Run()
        {
            await Miko.Say("Please stand up and follow the booth staff.", standUpVoice);
            await Wait.Seconds(2f);
            await Miko.Say("Welcome, our god. I am the village shrine maiden.", introduceVoice, MikoExpression.Happy);
            await Miko.Say("I will teach you to use your power.", teachVoice);
        }
    }
}
