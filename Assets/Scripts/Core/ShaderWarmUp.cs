using UnityEngine;

namespace MouthOfGod.Core
{
    /// <summary>
    /// 使うシェーダーの変換を、最初の場面が出る前に済ませます。
    /// </summary>
    /// <remarks>
    /// <para>
    /// Unity エディタは、変換が終わるまで、その物を水色で仮に描きます。
    /// 体験の途中で変換が始まると、村や演出が水色に見えるので、先に済ませます。
    /// ビルドしたアプリでは水色になりませんが、初めて描くときの引っかかりを減らせます。
    /// </para>
    /// <para>
    /// 変換する物の一覧は、<c>Assets/Resources/ShaderWarmUpList</c> です。
    /// 新しいシェーダーを使い始めたときと、描画の設定を変えたときは、一覧に記録を足します。
    /// 手順は docs/shader-warm-up.md にあります。
    /// </para>
    /// </remarks>
    internal static class ShaderWarmUp
    {
        private const string ListName = "ShaderWarmUpList";

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void WarmUpBeforeFirstScene()
        {
            var list = Resources.Load<ShaderVariantCollection>(ListName);
            if (list == null)
            {
                Debug.LogWarning($"[ShaderWarmUp] 一覧（Assets/Resources/{ListName}）がないので、先に変換できません。");
                return;
            }

            float startedAt = Time.realtimeSinceStartup;
#if UNITY_EDITOR
            WarmUpWithProgressBar(list);
#else
            list.WarmUp();
#endif
            Debug.Log($"[ShaderWarmUp] シェーダーの準備に {Time.realtimeSinceStartup - startedAt:F1} 秒かかりました。");
        }

#if UNITY_EDITOR
        // 初めての Play では 1 分ほどかかるので、止まったように見えないよう、進み具合を出します。
        private static void WarmUpWithProgressBar(ShaderVariantCollection list)
        {
            // 後回しの変換を許したままだと、変換の終わりを待たずに戻ります。
            bool wasAsync = UnityEditor.ShaderUtil.allowAsyncCompilation;
            UnityEditor.ShaderUtil.allowAsyncCompilation = false;
            try
            {
                while (!list.WarmUpProgressively(1))
                {
                    UnityEditor.EditorUtility.DisplayProgressBar(
                        "シェーダーの準備",
                        "初めての Play と、描画の設定を変えたあとだけ、時間がかかります。",
                        list.warmedUpVariantCount / (float)list.variantCount);
                }
            }
            finally
            {
                UnityEditor.EditorUtility.ClearProgressBar();
                UnityEditor.ShaderUtil.allowAsyncCompilation = wasAsync;
            }
        }
#endif
    }
}
