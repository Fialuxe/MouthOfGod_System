using System.Collections.Generic;
using MouthOfGod.Core;
using UnityEngine;

namespace MouthOfGod.Food
{
    /// <summary>
    /// 雲を口に入れている間、いまの食感で生まれる食べ物の影を、視線の少し上の霞に映します。
    /// </summary>
    /// <remarks>
    /// <para>
    /// チュートリアルで、食感と食べ物を結び付ける補助に使います。本編では出しません。
    /// 食感より先に影を見せないよう、食感が変わってから <c>Appear After Seconds</c> だけ待って出します。
    /// </para>
    /// <para>濃さは、段ごとに <see cref="Show"/> で受け取ります。</para>
    /// </remarks>
    public sealed class FoodShadow : MonoBehaviour
    {
        // 字幕（MikoSpeech の Pitch Range）が見下ろす頭を追うのは、ここまでです。同じ角度で止めて、字幕と重ならないようにします。
        const float LowestPitchDegrees = -55f;

        static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");

        [Tooltip("影の材質です（MouthOfGod/Food Shadow）。")]
        [SerializeField] Material material;

        [Tooltip("影の後ろの霞の材質です（MouthOfGod/Food Shadow Mist）。柱や海に重なっても、影の濃さが同じに見えるようにします。")]
        [SerializeField] Material mistMaterial;

        [Tooltip("食感が変わってから、影を出すまでの秒数です。実機のモーターが 100 % 動くのに約 1 秒かかるので（MS_PER_PERCENT = 10）、感じ終わる前に影で答えを見せない値にしています。モーターの速さを測り直したら、合わせて直します。")]
        [SerializeField, Min(0f)] float appearAfterSeconds = 1f;

        [Tooltip("目から影までの距離（m）です。字幕（MikoSpeech の 0.7 m）と同じにして、目のピントを合わせ直さずに済むようにします。")]
        [SerializeField, Min(0.1f)] float distanceMeters = 0.7f;

        [Tooltip("視線より、この角度だけ上に出します（度）。字幕は 12 度下に出ます。上下を同じだけ空けて、狙う相手を影でふさがないようにします。")]
        [SerializeField] float aboveGazeDegrees = 12f;

        [Tooltip("影のいちばん長い辺（m）です。0.7 m 先で約 10 度の大きさになり、視線の中央の上下 7 度には掛かりません。")]
        [SerializeField, Min(0.01f)] float sizeMeters = 0.12f;

        [Tooltip("霞の直径（m）です。内側の 7 割が濃く、外側はぼけます。影のいちばん長い辺が、濃い所に収まる大きさにします。")]
        [SerializeField, Min(0.01f)] float mistMeters = 0.2f;

        readonly Dictionary<GameObject, GameObject> _models = new Dictionary<GameObject, GameObject>();
        MaterialPropertyBlock _block;
        GameObject _shown;
        GameObject _mist;
        TextureId _texture;
        float _opacity;
        float _feltSince;
        bool _wasTasting;

        /// <summary>影が見えている間 <see langword="true"/> です。</summary>
        public bool IsVisible => _shown != null;

        /// <summary>影を出せるようにします。実際に出るのは、雲を口に入れている間だけです。</summary>
        /// <param name="opacity">影の濃さ（0〜1）です。0 なら出しません。</param>
        public void Show(float opacity)
        {
            _opacity = Mathf.Clamp01(opacity);
            // 雲を口に入れたまま段が変わっても、食感を感じる時間を最初から数え直します。
            _wasTasting = false;
        }

        /// <summary>影を出さないようにします。</summary>
        public void Hide()
        {
            _opacity = 0f;
            Display(null);
        }

        void OnDisable() => Display(null);

        // 頭が動いたあとに置くため、LateUpdate で行います。
        void LateUpdate()
        {
            PlayerRig rig = PlayerRig.Current;
            bool isTasting = rig != null && rig.Fork != null && rig.Fork.IsLoaded && rig.Fork.InMouth && rig.Device != null;
            if (isTasting && (!_wasTasting || !rig.Device.Current.Equals(_texture)))
            {
                _texture = rig.Device.Current;
                _feltSince = Time.time;
            }
            _wasTasting = isTasting;

            bool isReady = isTasting && _opacity > 0f && !_texture.IsEmpty && Time.time - _feltSince >= appearAfterSeconds;
            // 歩いて場所が変わると生まれる物も変わるので、毎フレーム引き直します。
            Display(isReady && rig.FoodSpawner is FoodSpawner spawner ? spawner.Preview(_texture) : null);
            if (_shown != null) Place(rig.Head);
        }

        void Display(GameObject food)
        {
            GameObject model = food != null ? ModelOf(food) : null;
            if (_shown != null && _shown != model) _shown.SetActive(false);
            _shown = model;
            if (_mist != null) _mist.SetActive(_shown != null);
            if (_shown == null) return;

            if (_mist == null) _mist = BuildMist();
            _shown.SetActive(true);
            _block ??= new MaterialPropertyBlock();
            Color color = material.GetColor(BaseColorId);
            color.a = _opacity;
            _block.SetColor(BaseColorId, color);
            foreach (Renderer part in _shown.GetComponentsInChildren<Renderer>()) part.SetPropertyBlock(_block);
        }

        void Place(Transform head)
        {
            Vector3 gaze = head.forward;
            float pitch = Mathf.Max(LowestPitchDegrees, Mathf.Asin(Mathf.Clamp(gaze.y, -1f, 1f)) * Mathf.Rad2Deg) + aboveGazeDegrees;
            // 真下を見ているときは、頭の上の向きが、体の前の向きです。
            Vector3 front = Vector3.ProjectOnPlane(gaze.y < -0.99f ? head.up : gaze, Vector3.up).normalized;
            Vector3 direction = Quaternion.AngleAxis(-pitch, Vector3.Cross(Vector3.up, front)) * front;
            Quaternion rotation = Quaternion.LookRotation(direction, Vector3.up);
            Vector3 position = head.position + direction * distanceMeters;
            _shown.transform.SetPositionAndRotation(position, rotation);
            _mist.transform.SetPositionAndRotation(position, rotation);
            _mist.transform.localScale = Vector3.one * mistMeters;
        }

        GameObject ModelOf(GameObject food)
        {
            if (!_models.TryGetValue(food, out GameObject model))
            {
                model = Build(food);
                _models.Add(food, model);
            }
            return model;
        }

        GameObject BuildMist()
        {
            var mesh = new Mesh
            {
                name = "Food Shadow Mist",
                vertices = new[] { new Vector3(-0.5f, -0.5f), new Vector3(-0.5f, 0.5f), new Vector3(0.5f, 0.5f), new Vector3(0.5f, -0.5f) },
                uv = new[] { Vector2.zero, Vector2.up, Vector2.one, Vector2.right },
                triangles = new[] { 0, 1, 2, 0, 2, 3 },
            };
            var mist = new GameObject("Mist", typeof(MeshFilter), typeof(MeshRenderer));
            mist.transform.SetParent(transform, false);
            mist.GetComponent<MeshFilter>().sharedMesh = mesh;
            mist.GetComponent<MeshRenderer>().sharedMaterial = mistMaterial;
            return mist;
        }

        // 食べ物の Prefab をそのまま置くと、落ちたり届いたりするので、形だけを写します。
        GameObject Build(GameObject food)
        {
            var root = new GameObject("Shadow of " + food.name);
            root.transform.SetParent(transform, false);
            var turned = new GameObject("Shape").transform;
            turned.SetParent(root.transform, false);

            // きのこなど、Prefab の根元で向きを直している物があるので、その向きは残します。
            Matrix4x4 toFood = Matrix4x4.Rotate(food.transform.localRotation) * food.transform.worldToLocalMatrix;
            var bounds = new Bounds();
            bool hasBounds = false;
            foreach (Renderer source in food.GetComponentsInChildren<Renderer>())
            {
                Mesh mesh = source is SkinnedMeshRenderer skinned ? skinned.sharedMesh
                    : source.TryGetComponent(out MeshFilter filter) ? filter.sharedMesh : null;
                if (mesh == null) continue;

                var part = new GameObject(source.name, typeof(MeshFilter), typeof(MeshRenderer));
                part.transform.SetParent(turned, false);
                Matrix4x4 local = toFood * source.transform.localToWorldMatrix;
                part.transform.localPosition = local.GetPosition();
                part.transform.localRotation = local.rotation;
                part.transform.localScale = local.lossyScale;
                part.GetComponent<MeshFilter>().sharedMesh = mesh;
                var materials = new Material[mesh.subMeshCount];
                for (int i = 0; i < materials.Length; i++) materials[i] = material;
                part.GetComponent<MeshRenderer>().sharedMaterials = materials;

                Bounds partBounds = GeometryUtility.CalculateBounds(CornersOf(mesh.bounds), local);
                if (hasBounds) bounds.Encapsulate(partBounds);
                else bounds = partBounds;
                hasBounds = true;
            }

            // 魚のように平たい物は、横から見ると線になるので、上から見た形にします。
            bool isFlat = bounds.size.y < 0.5f * Mathf.Min(bounds.size.x, bounds.size.z);
            Quaternion turn = isFlat ? Quaternion.Euler(-90f, 0f, 0f) : Quaternion.identity;
            float longest = Mathf.Max(bounds.size.x, bounds.size.y, bounds.size.z);
            float scale = longest > 0f ? sizeMeters / longest : 1f;
            turned.localScale = Vector3.one * scale;
            turned.localRotation = turn;
            turned.localPosition = turn * (-bounds.center * scale);
            return root;
        }

        static Vector3[] CornersOf(Bounds bounds)
        {
            var corners = new Vector3[8];
            for (int i = 0; i < corners.Length; i++)
            {
                var sign = new Vector3((i & 1) == 0 ? -1f : 1f, (i & 2) == 0 ? -1f : 1f, (i & 4) == 0 ? -1f : 1f);
                corners[i] = bounds.center + Vector3.Scale(bounds.extents, sign);
            }
            return corners;
        }
    }
}
