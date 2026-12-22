using MouthOfGod.Core;
using MouthOfGod.Device;

namespace MouthOfGod.Flow
{
    /// <summary>噛んでいる間に出す食感への入口です。</summary>
    /// <remarks>有効なリグが無いときは、何もしません。</remarks>
    public static class Textures
    {
        /// <summary>この場面の間だけ、出す食感と間隔を変えます。</summary>
        /// <param name="ids">出す食感の ID です。</param>
        /// <param name="intervalSeconds">切り替わる間隔（秒）です。</param>
        /// <remarks>場面が終わったら <see cref="UseAll"/> で戻します。</remarks>
        public static void Use(string[] ids, float intervalSeconds) => Device?.UseTextures(ids, intervalSeconds);

        /// <summary>本編と同じ、すべての食感に戻します。</summary>
        public static void UseAll() => Device?.UseAllTextures();

        static MockDevice Device => PlayerRig.Current != null ? PlayerRig.Current.Device as MockDevice : null;
    }
}
