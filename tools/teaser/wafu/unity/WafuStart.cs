using UnityEditor;using UnityEditor.SceneManagement;using UnityEngine;using System.Linq;
public static class WafuStart { public static void Run(){
  EditorSceneManager.OpenScene("Assets/Scenes/Main.unity");
  foreach(var g in Object.FindObjectsByType<Transform>(FindObjectsInactive.Include,FindObjectsSortMode.None).Select(t=>t.gameObject).ToArray()){
    if(g.name=="Quest Rig") g.SetActive(false); if(g.name=="Desktop Rig") g.SetActive(true); if(g.name=="Flow"||g.name=="Mist Curtain"||g.name=="AprilTag Detection") g.SetActive(false); }
  EditorApplication.EnterPlaymode(); } }
