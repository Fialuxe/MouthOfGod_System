using System.Collections.Generic;
using MouthOfGod.Amaze;
using MouthOfGod.Core;
using MouthOfGod.Food;
using MouthOfGod.Village;
using TMPro;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// A MAZE. 版の舞台です。カメラと神の口の置き方、文字、食べ物の吐き出しをまとめます。
    /// </summary>
    /// <remarks>
    /// 遊ぶ版（<see cref="AmazeGame"/>）と映像（<see cref="AmazeFilm"/>）が、同じ舞台を使います。
    /// そのため、映像に映る村・村人・絵馬・火は、どれもゲームで実際に起きるものです。
    /// </remarks>
    public sealed class AmazeStage : MonoBehaviour
    {
        private const float TextDepth = 0.2f;
        private const float TextViewHeight = 10f; // 文字の座標で、画面の高さがいくつか
        private const float InsideFieldOfView = 62f;
        private const float ShakeDecayPerSecond = 7f;

        private const float EnoughClearanceDegrees = 38f;
        private const float AwayFromOthers = 0.045f;

        private static readonly float[] ViewDegrees = { 0f, 20f, -20f, 40f, -40f, 60f, -60f };
        private static readonly Vector3 EyeInMouth = new Vector3(0f, 0.02f, -0.62f);
        private static readonly int TopId = Shader.PropertyToID("_Top");
        private static readonly int BottomId = Shader.PropertyToID("_Bottom");
        private static readonly int SeaFoamColorId = Shader.PropertyToID("_SurfFoam_Color");

        [SerializeField]
        [Tooltip("眺めるカメラです。絵馬がこちらを向くように、MainCamera のタグを付けます。")]
        private Camera _camera;

        [SerializeField]
        private GodMouth _mouth;

        [SerializeField]
        [Tooltip("食べ物が出る位置です。口の子に置きます。")]
        private Transform _spitPoint;

        [SerializeField]
        private MouthDevice _device;

        [SerializeField]
        private FoodSpawner _spawner;

        [SerializeField]
        [Tooltip("食べ物の飛ばし方です。FoodSpawner に入れたものと同じにします。")]
        private FoodLaunchSettings _launchSettings;

        [SerializeField]
        private ForkProp _fork;

        [SerializeField]
        [Tooltip("大きい文字です。")]
        private ChewyText _headline;

        [SerializeField]
        [Tooltip("小さい文字です。")]
        private ChewyText _caption;

        [SerializeField]
        [Tooltip("背景の材質です。Play のたびに複製して使います。")]
        private Material _backdrop;

        [SerializeField]
        [Tooltip("映像の台本が名前で選ぶ食べ物です。")]
        private GameObject[] _foods = new GameObject[0];

        private Material _backdropCopy;
        private Vector3 _eyePosition;
        private Quaternion _eyeRotation = Quaternion.identity;
        private bool _isInside;
        private float _shake;

        public Camera Camera => _camera;

        public GodMouth Mouth => _mouth;

        public MouthDevice Device => _device;

        public ForkProp Fork => _fork;

        public ChewyText Headline => _headline;

        public ChewyText Caption => _caption;

        /// <summary>口の大きさです。口の中からの眺めにするとき、口をこの倍率で置きます。</summary>
        public float InsideScale { get; set; } = 0.3f;

        private void Awake()
        {
            _backdropCopy = new Material(_backdrop);
            RenderSettings.skybox = _backdropCopy;
            HideSeaFoam();
        }

        private void LateUpdate()
        {
            _shake *= Mathf.Exp(-ShakeDecayPerSecond * Time.deltaTime);
            ApplyView();
        }

        private void OnDestroy()
        {
            Destroy(_backdropCopy);
        }

        /// <summary>カメラを神の口の中に置き、歯の間から外を眺めます。</summary>
        /// <param name="eye">目の位置です。ワールド座標です。</param>
        /// <param name="target">見る先です。ワールド座標です。</param>
        public void LookFromInsideMouth(Vector3 eye, Vector3 target)
        {
            _isInside = true;
            _camera.fieldOfView = InsideFieldOfView;
            _eyePosition = eye;
            _eyeRotation = Quaternion.LookRotation(target - eye);
            ApplyView();
        }

        /// <summary>カメラを口の外に置きます。口の位置は変えません。</summary>
        /// <param name="eye">目の位置です。ワールド座標です。</param>
        /// <param name="target">見る先です。ワールド座標です。</param>
        /// <param name="fieldOfView">上下の画角です。単位は度です。</param>
        public void LookFromOutside(Vector3 eye, Vector3 target, float fieldOfView)
        {
            _isInside = false;
            _camera.fieldOfView = fieldOfView;
            _eyePosition = eye;
            _eyeRotation = Quaternion.LookRotation(target - eye);
            ApplyView();
        }

        /// <summary>口を空中に置き、指定した方を向けます。</summary>
        /// <param name="position">唇の位置です。ワールド座標です。</param>
        /// <param name="target">口が向く先です。ワールド座標です。</param>
        /// <param name="scale">口の幅です。単位はメートルです。</param>
        public void PlaceMouth(Vector3 position, Vector3 target, float scale)
        {
            _mouth.transform.SetPositionAndRotation(position, Quaternion.LookRotation(target - position));
            _mouth.transform.localScale = Vector3.one * scale;
        }

        /// <summary>画面を揺らします。</summary>
        /// <param name="strength">揺れの大きさです。噛む 1 回で 1 です。</param>
        public void ShakeView(float strength)
        {
            _shake = Mathf.Max(_shake, strength);
        }

        /// <summary>空の色を変えます。</summary>
        /// <param name="top">上の色です。</param>
        /// <param name="bottom">下の色です。</param>
        public void PaintBackdrop(Color top, Color bottom)
        {
            _backdropCopy.SetColor(TopId, top);
            _backdropCopy.SetColor(BottomId, bottom);
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = Color.Lerp(top, Color.white, 0.55f) * 0.8f;
            RenderSettings.ambientEquatorColor = Color.Lerp(bottom, Color.white, 0.5f) * 0.6f;
            RenderSettings.ambientGroundColor = bottom * 0.35f;
        }

        /// <summary>文字を画面のどこに置くかを決めます。</summary>
        /// <param name="text">置く文字です。null は渡せません。</param>
        /// <param name="center">中心です。画面の左下が (0, 0)、右上が (1, 1) です。</param>
        /// <param name="size">収める幅と高さです。画面全体を 1 とした割合です。</param>
        public void PlaceText(ChewyText text, Vector2 center, Vector2 size)
        {
            float viewHeight = 2f * TextDepth * Mathf.Tan(_camera.fieldOfView * 0.5f * Mathf.Deg2Rad);
            float viewWidth = viewHeight * _camera.aspect;
            text.transform.localPosition = new Vector3((center.x - 0.5f) * viewWidth, (center.y - 0.5f) * viewHeight, TextDepth);
            text.transform.localRotation = Quaternion.identity;
            text.transform.localScale = Vector3.one * (viewHeight / TextViewHeight);
            var label = text.GetComponent<TextMeshPro>();
            label.rectTransform.sizeDelta = new Vector2(size.x * TextViewHeight * _camera.aspect, size.y * TextViewHeight);
        }

        /// <summary>名前で食べ物を選びます。</summary>
        /// <param name="foodName">Prefab の名前です。</param>
        /// <returns>見つかった Prefab です。なければ <see langword="null"/> です。</returns>
        public GameObject FindFood(string foodName)
        {
            foreach (GameObject food in _foods)
            {
                if (food != null && food.name == foodName)
                {
                    return food;
                }
            }

            Debug.LogError($"[AmazeStage] 食べ物「{foodName}」が Foods にありません。", this);
            return null;
        }

        /// <summary>いま立っている場所で、その食感から生まれる食べ物を返します。生みはしません。</summary>
        /// <param name="texture">食感です。</param>
        /// <returns>食べ物の Prefab です。なければ <see langword="null"/> です。</returns>
        public GameObject PreviewFood(TextureId texture)
        {
            return _spawner.Preview(texture);
        }

        /// <summary>場所に、その食べ物を欲しがらせます。</summary>
        /// <param name="field">場所の ID です。</param>
        /// <param name="food">欲しがらせる食べ物です。その場所に欲しがる人がいるものにします。</param>
        /// <returns>欲しがった村人です。出せなければ <see langword="null"/> です。</returns>
        public VillagerMood OpenWish(string field, GameObject food)
        {
            FieldStages stages = FindField(field);
            stages.Open(food);
            return FindVillagerWanting(stages, food);
        }

        /// <summary>場所の部品を返します。</summary>
        /// <param name="field">場所の ID です。</param>
        /// <returns>場所です。なければ <see langword="null"/> です。</returns>
        public FieldStages FindField(string field)
        {
            return Fields.Find(new FieldId(field)) as FieldStages;
        }

        /// <summary>その食べ物で助かる村人を返します。</summary>
        /// <param name="stages">探す場所です。null は渡せません。</param>
        /// <param name="food">欲しがっている食べ物です。</param>
        /// <returns>助かる村人です。いなければ <see langword="null"/> です。</returns>
        public VillagerMood FindVillagerWanting(FieldStages stages, GameObject food)
        {
            foreach (FieldStep step in stages.GetComponentsInChildren<FieldStep>(includeInactive: true))
            {
                if (step.Food == food && step.Helped.Count > 0)
                {
                    return step.Helped[0];
                }
            }

            return null;
        }

        /// <summary>口から食べ物を出し、狙った位置へ飛ばします。</summary>
        /// <param name="food">出す食べ物です。null は渡せません。</param>
        /// <param name="target">落とす位置です。ワールド座標です。</param>
        /// <returns>生まれた食べ物です。</returns>
        public GameObject SpitFoodAt(GameObject food, Vector3 target)
        {
            AimSpitAt(target);
            var texture = new TextureId("amaze-" + food.name);
            _spawner.Override(texture, food);
            GameObject spawned = _spawner.Spawn(texture);
            _spawner.ClearOverrides();
            return spawned;
        }

        /// <summary>次に吐く物が、狙った位置に落ちるように向きを合わせます。</summary>
        /// <param name="target">落とす位置です。ワールド座標です。</param>
        public void AimSpitAt(Vector3 target)
        {
            _spitPoint.rotation = SpitAim.GetFacingToHit(_spitPoint.position, target, _launchSettings);
        }

        /// <summary>いる場所の願いを、順にすべて叶えます。食べ物は飛ばしません。</summary>
        /// <param name="field">場所の ID です。</param>
        /// <param name="count">叶える数です。残りが少なければ、あるだけ叶えます。</param>
        /// <returns>助かった村人です。</returns>
        public List<VillagerMood> GrantWishes(string field, int count)
        {
            var helped = new List<VillagerMood>();
            FieldStages stages = FindField(field);
            for (int i = 0; i < count && stages.CanOpen && stages.Open(); i++)
            {
                GameObject food = stages.Current;
                helped.Add(FindVillagerWanting(stages, food));
                stages.Receive(food);
            }

            return helped;
        }

        /// <summary>ほかの村人が手前に重ならない、村人を眺める向きを返します。</summary>
        /// <param name="villager">眺める村人です。null は渡せません。</param>
        /// <param name="distance">村人からカメラまでの距離です。単位はメートルです。</param>
        /// <returns>村人からカメラへ向かう、水平な長さ 1 の向きです。なるべく正面に近いものを選びます。</returns>
        public Vector3 GetClearViewDirection(VillagerMood villager, float distance)
        {
            Vector3 best = villager.transform.forward;
            float bestClearance = -1f;
            foreach (float degrees in ViewDegrees)
            {
                Vector3 direction = Quaternion.Euler(0f, degrees, 0f) * villager.transform.forward;
                float clearance = GetClearanceDegrees(villager, direction, distance);
                if (clearance >= EnoughClearanceDegrees)
                {
                    return direction;
                }

                if (clearance > bestClearance)
                {
                    bestClearance = clearance;
                    best = direction;
                }
            }

            return best;
        }

        /// <summary>落とした物に、隣の人でなくその村人が反応する位置を返します。</summary>
        /// <param name="villager">反応させる村人です。null は渡せません。</param>
        /// <returns>村人のすぐそばで、いちばん近い別の村人から離れた側の位置です。</returns>
        public Vector3 GetSpotOnlyFor(VillagerMood villager)
        {
            Vector3 position = villager.transform.position;
            Vector3 nearest = Vector3.positiveInfinity;
            foreach (VillagerMood other in FindObjectsByType<VillagerMood>(FindObjectsSortMode.None))
            {
                if (other != villager
                    && (other.transform.position - position).sqrMagnitude < (nearest - position).sqrMagnitude)
                {
                    nearest = other.transform.position;
                }
            }

            Vector3 away = position - nearest;
            away.y = 0f;
            return position + away.normalized * AwayFromOthers;
        }

        /// <summary>食べ物の見本を作ります。落ちも、届きもしません。</summary>
        /// <param name="food">見本にする食べ物です。null は渡せません。</param>
        /// <param name="size">いちばん長い辺の長さです。単位はメートルです。</param>
        /// <returns>新しい見本です。使い終わったら、呼び出し側が破棄します。</returns>
        public GameObject CreateFoodSample(GameObject food, float size)
        {
            GameObject model = Instantiate(food);
            model.GetComponent<Rigidbody>().isKinematic = true;
            model.GetComponent<FoodItem>().enabled = false;
            Renderer[] renderers = model.GetComponentsInChildren<Renderer>();
            Bounds bounds = renderers[0].bounds;
            foreach (Renderer part in renderers)
            {
                bounds.Encapsulate(part.bounds);
            }

            // 見た目の中心で回るように、中心に置いた親へ入れます。
            var sample = new GameObject(food.name + " Sample");
            sample.transform.position = bounds.center;
            model.transform.SetParent(sample.transform, worldPositionStays: true);
            if (bounds.size.z > bounds.size.x)
            {
                // 魚やエビを正面から見ると細い棒に見えるので、長い辺を横に向けます。
                model.transform.RotateAround(bounds.center, Vector3.up, 90f);
            }

            sample.transform.localScale = Vector3.one * (size / Mathf.Max(bounds.size.x, bounds.size.y, bounds.size.z));
            return sample;
        }

        /// <summary>食べ物が落ちても、村が反応しないようにします。神話の場面のように、遊びの外で吐くときに使います。</summary>
        public void StopDeliveries()
        {
            foreach (DeliveryZone zone in FindObjectsByType<DeliveryZone>(FindObjectsSortMode.None))
            {
                foreach (Collider area in zone.GetComponents<Collider>())
                {
                    if (area.isTrigger)
                    {
                        area.enabled = false;
                    }
                }
            }
        }

        // 海の材質には、濃い青の泡の模様があります。模様が海より大きいので、
        // 流れてくると、海の全体が 0.4 秒ほど濃い青一色になります。
        // 本編と共有する材質は変えず、このシーンの海だけ、泡を透明にします。
        private static void HideSeaFoam()
        {
            foreach (MeshRenderer surface in FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
            {
                if (surface.sharedMaterial != null && surface.sharedMaterial.HasProperty(SeaFoamColorId))
                {
                    surface.material.SetColor(SeaFoamColorId, Color.clear);
                }
            }
        }

        private static float GetClearanceDegrees(VillagerMood villager, Vector3 direction, float distance)
        {
            float clearance = 180f;
            Vector3 eye = villager.transform.position + direction * distance;
            foreach (VillagerMood other in FindObjectsByType<VillagerMood>(FindObjectsSortMode.None))
            {
                Vector3 offset = other.transform.position - eye;
                offset.y = 0f;
                if (other != villager && offset.magnitude < distance)
                {
                    clearance = Mathf.Min(clearance, Vector3.Angle(offset, -direction));
                }
            }

            return clearance;
        }

        private void ApplyView()
        {
            float time = Time.time;
            Quaternion sway = Quaternion.Euler(
                0.35f * Mathf.Sin(time * 0.9f) + _shake * 2.2f * Mathf.Sin(time * 71f),
                0.35f * Mathf.Sin(time * 0.7f + 1f),
                _shake * 1.6f * Mathf.Sin(time * 53f));
            _camera.transform.SetPositionAndRotation(_eyePosition, _eyeRotation * sway);
            if (_isInside)
            {
                Transform eye = _camera.transform;
                _mouth.transform.localScale = Vector3.one * InsideScale;
                _mouth.transform.SetPositionAndRotation(
                    eye.position - eye.rotation * (EyeInMouth * InsideScale), eye.rotation);
            }
        }
    }
}
