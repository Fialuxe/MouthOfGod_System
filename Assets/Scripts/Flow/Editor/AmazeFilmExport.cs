using System;
using UnityEditor;
using UnityEditor.SceneManagement;

namespace MouthOfGod.Flow.EditorTools
{
    /// <summary>
    /// 応募用の映像を、画面を出さずに撮る入口です。
    /// </summary>
    /// <remarks>
    /// コマンドラインの <c>-executeMethod</c> から呼びます。引数は <see cref="AmazeShow"/> にあります。
    /// 撮り終えると自分で閉じるので、<c>-quit</c> は付けません。
    /// </remarks>
    public static class AmazeFilmExport
    {
        private const string ScenePath = "Assets/Scenes/Amaze.unity";

        /// <summary>A MAZE. 版のシーンを開き、Play を始めます。</summary>
        public static void RecordFilm()
        {
            EditorSceneManager.OpenScene(ScenePath);
            EditorApplication.EnterPlaymode();
        }

        // Play を始めるとコードが読み直されて登録が消えるので、読み込みのたびに登録します。
        [InitializeOnLoadMethod]
        private static void WatchForFilmEnd()
        {
            if (UnityEngine.Application.isBatchMode && Array.IndexOf(Environment.GetCommandLineArgs(), "-amazeFilm") >= 0)
            {
                EditorApplication.playModeStateChanged += EditorApplication_PlayModeStateChanged;
            }
        }

        private static void EditorApplication_PlayModeStateChanged(PlayModeStateChange change)
        {
            if (change == PlayModeStateChange.EnteredEditMode)
            {
                EditorApplication.Exit(0);
            }
        }
    }
}
