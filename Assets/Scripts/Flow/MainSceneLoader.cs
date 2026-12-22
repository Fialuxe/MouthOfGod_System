using UnityEngine;
using UnityEngine.SceneManagement;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// チュートリアルのシーンから始めたときに、Main シーンを重ねて読み込みます。
    /// </summary>
    /// <remarks>
    /// 体験者のリグ・巫女・雲・進行役は Main シーンにあります。
    /// Main から始めたときは、もう開いているので何もしません。
    /// </remarks>
    public sealed class MainSceneLoader : MonoBehaviour
    {
        [Tooltip("重ねて読み込むシーンの名前です。Build Settings に登録してあるシーンにします。")]
        [SerializeField] string mainScene = "Main";

        void Awake()
        {
            if (SceneManager.GetSceneByName(mainScene).IsValid()) return;
            if (!Application.CanStreamedLevelBeLoaded(mainScene))
            {
                Debug.LogError($"[MainSceneLoader] シーン「{mainScene}」が Build Settings にないので、始められません。", this);
                return;
            }
            SceneManager.LoadSceneAsync(mainScene, LoadSceneMode.Additive);
        }
    }
}
