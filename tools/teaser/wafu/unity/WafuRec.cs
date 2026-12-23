#if UNITY_EDITOR
using System;using System.Collections;using System.Collections.Generic;using System.IO;using System.Linq;
using MouthOfGod.Core;using MouthOfGod.Flow;using MouthOfGod.Food;using MouthOfGod.Village;
using UnityEditor;using UnityEngine;
namespace MouthOfGod.Rec {
[DefaultExecutionOrder(32000)]
public sealed class WafuRec : MonoBehaviour {
  static string Out => Environment.GetEnvironmentVariable("WAFU_OUT");
  [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
  static void Boot(){ if(string.IsNullOrEmpty(Out)) return; Time.captureFramerate=24; new GameObject("WafuRec").AddComponent<WafuRec>(); }
  RenderTexture rt; Texture2D tex; Camera pov, close, mid, chase; Transform food_; Vector3 tgt, bk, sd; string shot; int n; bool rec; Transform head; StreamWriter log; string hit="";
  void L(string s){ log.WriteLine(s); log.Flush(); Debug.Log("[REC] "+s); }
  IEnumerator Start(){
    log=new StreamWriter(Out+"/log.txt");
    rt=new RenderTexture(1920,1080,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB){antiAliasing=4}; tex=new Texture2D(1920,1080,TextureFormat.RGB24,false);
    for(int i=0;i<12;i++) yield return null;
    var rig=PlayerRig.Current; head=rig.Head; L("rig "+rig.name+" head "+head.position+" mouth "+rig.Mouth.position);
    foreach(var b in rig.GetComponentsInChildren<MonoBehaviour>()) if(b.GetType().Name=="DesktopHead") b.enabled=false;
    pov=head.GetComponent<Camera>(); L("fov "+pov.fieldOfView+" clear "+pov.clearFlags);
    close=Instantiate(pov.gameObject).GetComponent<Camera>(); foreach(Transform c in close.transform) Destroy(c.gameObject); foreach(var m in close.GetComponents<MonoBehaviour>()) if(!m.GetType().Name.Contains("UniversalAdditional")) Destroy(m); var al=close.GetComponent<AudioListener>(); if(al) Destroy(al);
    close.enabled=false; close.allowHDR=true; close.tag="Untagged"; close.transform.SetParent(null); close.fieldOfView=32; close.nearClipPlane=.01f; mid=Instantiate(close.gameObject).GetComponent<Camera>(); mid.fieldOfView=38; chase=Instantiate(close.gameObject).GetComponent<Camera>(); chase.fieldOfView=48;
    foreach(var a in FindObjectsByType<StandArea>(FindObjectsSortMode.None)) L("stand "+a.Field+" "+a.transform.position);
    foreach(var f in Fields.All) L("field "+f.Field+" "+((Component)f).transform.position+" canopen "+f.CanOpen);
    string only=Environment.GetEnvironmentVariable("WAFU_ONLY")??"";
    foreach(var s in new[]{"mountain:apple:placeholder-e","village:carrot:placeholder-e","sea:fish:placeholder-e","grass:pig:placeholder-e","village:pumpkin:placeholder-f","grass:cow:placeholder-f","mountain:chestnut:placeholder-a"}){ var p=s.Split(':'); if(only!=""&&!only.Split(',').Contains(p[1])) continue; yield return Shoot(p[0],p[1],p[2]); }
    L("DONE"); System.Diagnostics.Process.GetCurrentProcess().Kill();
  }
  IEnumerator Shoot(string fid,string food,string texture){
    var all=Fields.All.ToList(); var fr=all.FirstOrDefault(x=>x.Field.ToString().StartsWith(fid.Substring(0,3))); if(fr==null){ L("no field "+fid); yield break; }
    foreach(var x in all) x.Restart(); for(int i=0;i<24;i++) yield return null;
    var stand=FindObjectsByType<StandArea>(FindObjectsSortMode.None).First(a=>a.Field==fr.Field);
    var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Food/"+food+".prefab"); string want=food=="chestnut"?"apple":food;
    bool ok=fr.Open(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Food/"+want+".prefab")); 
    for(int i=0;i<40;i++) yield return null;
    var root=(Component)fr; var who=root.GetComponentsInChildren<VillagerMood>().FirstOrDefault(m=>m.IsWorried&&m.GetComponentInChildren<VillagerBubble>()!=null)??root.GetComponentsInChildren<VillagerMood>().FirstOrDefault(m=>m.IsWorried);
    var moods=root.GetComponentsInChildren<VillagerMood>().Where(m=>m.IsWorried).ToArray(); var plaque=FindObjectsByType<WishPlaque>(FindObjectsSortMode.None).Where(q=>q.isActiveAndEnabled).ToArray(); L("  plaques "+string.Join(" ",plaque.Select(q=>q.transform.position.ToString())));
    if(plaque.Length>0){ var pp=plaque[0].transform.position; who=moods.OrderBy(m=>{var d=m.transform.position-pp; d.y=0; return d.magnitude;}).First(); }
    L($"shot {food} open {ok} field {fr.Field} stand {stand.transform.position} villager {(who?who.name+" "+who.transform.position:"none")} worried {root.GetComponentsInChildren<VillagerMood>().Count(m=>m.IsWorried)}"); if(!who) yield break;
    Vector3 t=who.transform.position, h=stand.transform.position; h.y=head.position.y; Aim(h,t); 
    Vector3 back=h-t; back.y=0; back.Normalize(); Vector3 side=Vector3.Cross(Vector3.up,back);
    Vector3 mc=new Vector3(0,t.y,0); if(Vector3.Dot(mc-t,side)<0) side=-side; close.fieldOfView=29; mid.fieldOfView=38;
    close.transform.position=t+back*.50f+side*.16f+Vector3.up*.27f; close.transform.LookAt(Vector3.Lerp(t,mc,.10f)+Vector3.up*.10f);
    mid.transform.position=t+back*.72f+side*.18f+Vector3.up*.62f; mid.transform.LookAt(Vector3.Lerp(t,mc,.17f)+Vector3.up*.05f); tgt=Vector3.Lerp(t,mc,.4f); bk=back; sd=side;
    foreach(var hit_ in Physics.RaycastAll(t+Vector3.up*.1f,(close.transform.position-t-Vector3.up*.1f).normalized,.7f,~0,QueryTriggerInteraction.Ignore)) L("  blocked by "+hit_.collider.name);
    foreach(var f in all.SelectMany(x=>((Component)x).GetComponentsInChildren<VillagerMood>())) { }
    for(int i=0;i<240&&!(Standing.Field==fr.Field);i++) yield return null; for(int i=0;i<10;i++) yield return null;
    shot=food; n=0; rec=true; hit=""; Directory.CreateDirectory(Out+"/"+food+"_pov"); foreach(var k in new[]{"_close","_mid","_chase"}) Directory.CreateDirectory(Out+"/"+food+k); food_=null;
    
    for(int i=0;i<6;i++) yield return null;
    var sp=FindFirstObjectByType<FoodSpawner>(); var go=sp.Spawn(new TextureId(texture)); food_=go?go.transform:null; L($"  born frame {n} {(go?go.name:"null")} standing {Standing.Field}");
    pov.tag="Untagged"; close.tag="MainCamera"; bool landed=false; int doneAt=-1;
    for(int i=0;i<170;i++){ yield return null;
      if(!landed&&go&&go.TryGetComponent<FoodFlight>(out var fl)&&!fl.IsFlying){ landed=true; L($"  landed frame {n} at {go.transform.position} dist {Vector3.Distance(new Vector3(go.transform.position.x,0,go.transform.position.z),new Vector3(t.x,0,t.z)):F3}"); }
      if(doneAt<0&&(!who||!who.IsWorried||(food!="chestnut"&&landed&&!go))){ doneAt=n; L($"  answered frame {n} collapsed {who.IsCollapsed}"); }
      if(doneAt>0&&n>doneAt+80) break; }
    pov.tag="MainCamera"; close.tag="Untagged"; rec=false; L($"  end frames {n}");
  }
  void Aim(Vector3 h,Vector3 t){
    float best=9,bp=0; Vector3 flat=t-h; flat.y=0; var yaw=Quaternion.LookRotation(flat); Transform m=PlayerRig.Current.Mouth; var lp=head.InverseTransformPoint(m.position); var lr=Quaternion.Inverse(head.rotation)*m.rotation;
    for(float p=-10;p<75;p+=.25f){ var q=yaw*Quaternion.Euler(p,0,0); var mr=q*lr; Vector3 x=h+q*lp+mr*Vector3.forward*.35f, v=Vector3.zero, d=mr*Quaternion.AngleAxis(-8,Vector3.right)*Vector3.forward; float a=0;
      for(int i=0;i<150&&x.y>t.y+.03f;i++){ float pa=a; a=Mathf.Min(1,a+.02f/.2f); v+=d*4*(a-pa)+Physics.gravity*(.2f*a*.02f); x+=v*.02f; }
      float e=Vector2.Distance(new Vector2(x.x,x.z),new Vector2(t.x,t.z)); if(e<best){best=e;bp=p;} }
    head.SetPositionAndRotation(h,yaw*Quaternion.Euler(bp,0,0)); L($"  aim pitch {bp} err {best:F3} head {h}");
  }
  void LateUpdate(){ if(!rec) return; Snap(pov,"_pov"); Snap(close,"_close"); Snap(mid,"_mid"); if(food_!=null&&n<70){ var c=food_.TryGetComponent<FoodFlight>(out var fl)?fl.Center:food_.position; chase.transform.position=c+sd*-.22f+Vector3.up*.16f+bk*.30f; chase.transform.LookAt(Vector3.Lerp(c,tgt,.22f)); Snap(chase,"_chase"); } n++; }
  void Snap(Camera c,string k){ var o=c.targetTexture; float f=c.fieldOfView; if(k=="_pov") c.fieldOfView=50; c.targetTexture=rt; c.aspect=16f/9; c.Render(); RenderTexture.active=rt; tex.ReadPixels(new Rect(0,0,1920,1080),0,0); RenderTexture.active=null; c.targetTexture=o; if(k=="_pov") c.fieldOfView=f; File.WriteAllBytes($"{Out}/{shot}{k}/{n:D4}.jpg",tex.EncodeToJPG(96)); }
}}
#endif
