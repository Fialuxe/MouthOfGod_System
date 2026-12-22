using MouthOfGod.Tutorial;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>プロローグ（シナリオブック S1）の動画です。巫女の名乗りは、次の <see cref="Introduction"/> が受け持ちます。</summary>
    public sealed class Prologue : Chapter
    {
        [Tooltip("導入の動画を流す画面です。空なら、動画を飛ばして次の場面へ進みます。")]
        [SerializeField] VideoScreen screen;

        protected internal override bool OpensCurtainItself => screen != null && screen.HasVideo;

        protected override async Awaitable Run() => await Video.Play(screen);
    }
}
