using System.Collections.Generic;
using UnityEngine;

namespace MouthOfGod.Amaze
{
    /// <summary>
    /// 神の口です。唇・口の中・舌の形を、開き具合に合わせて毎フレーム作り直します。
    /// </summary>
    /// <remarks>
    /// <para>
    /// 口の座標は、幅がおよそ 1、前歯が z = 0、のどが負の z です。+z が、口の向いている方向です。
    /// 中にカメラを置くと口の中からの眺めになり、外から撮ると空に浮かぶ口になります。
    /// </para>
    /// <para>
    /// 唇からのどまでを 1 本の筒で作ります。継ぎ目がないので、横から村が透けません。
    /// </para>
    /// <para>
    /// シーンに 1 つだけ置きます。暗さをシェーダーの全体の値で渡すためです。
    /// </para>
    /// </remarks>
    [DefaultExecutionOrder(500)] // 動かす側が値を決めたあとに、形を作ります。
    public sealed class GodMouth : MonoBehaviour
    {
        private const int Sides = 72;
        private const int LipRows = 14;
        private const int CavityRows = 30;
        private const int TongueSides = 28;
        private const int TongueRows = 34;
        private const float HingeZ = -1.1f;
        private const float JawDegrees = 15f; // 片あごの、いちばん開いたときの角度
        private const float LipFrontZ = 0.15f;

        // 口の中の筒の、前から奥への断面です。x は z、y は半分の幅、z は半分の高さです。
        private static readonly Vector3[] CavityProfile =
        {
            new Vector3(0.06f, 0.49f, 0.20f),
            new Vector3(-0.10f, 0.54f, 0.27f),
            new Vector3(-0.30f, 0.56f, 0.31f),
            new Vector3(-0.55f, 0.54f, 0.33f),
            new Vector3(-0.80f, 0.45f, 0.31f),
            new Vector3(-1.00f, 0.34f, 0.25f),
            new Vector3(-1.20f, 0.22f, 0.18f),
            new Vector3(-1.55f, 0.15f, 0.13f),
            new Vector3(-2.00f, 0f, 0f),
        };

        private static readonly int WorldToMouthId = Shader.PropertyToID("_WorldToMouth");
        private static readonly int MouthOpenId = Shader.PropertyToID("_MouthOpen");
        private static readonly int LipOpeningId = Shader.PropertyToID("_LipOpening");
        private static readonly int InnerLightId = Shader.PropertyToID("_InnerLight");

        [SerializeField]
        [Tooltip("唇と口の中の材質です。")]
        private Material _fleshMaterial;

        [SerializeField]
        [Tooltip("歯ぐきの材質です。")]
        private Material _gumMaterial;

        [SerializeField]
        [Tooltip("歯の材質です。")]
        private Material _toothMaterial;

        [SerializeField]
        [Tooltip("舌の材質です。")]
        private Material _tongueMaterial;

        private readonly List<Vector3> _skinVertices = new List<Vector3>();
        private readonly List<Vector3> _tongueVertices = new List<Vector3>();
        private Mesh _skinMesh;
        private Mesh _tongueMesh;
        private Mesh _teethMesh;
        private Mesh _gumMesh;
        private Transform _upperJaw;
        private Transform _lowerJaw;

        /// <summary>口の開き具合です。0 で歯が合わさり、1 でいちばん開きます。</summary>
        public float Open { get; set; }

        /// <summary>唇のすぼめ具合です。0 で普通、1 で「う」の形です。</summary>
        public float Pucker { get; set; }

        /// <summary>舌を前へ伸ばす長さです。0 で口の中に収まり、1 で唇から大きく出ます。</summary>
        public float TongueOut { get; set; }

        /// <summary>舌の反りです。正で先が上がり、負で垂れます。</summary>
        public float TongueCurl { get; set; }

        /// <summary>閉じた口の中を、わずかに見せる明るさです。0 で真っ暗です。</summary>
        public float InnerLight { get; set; }

        /// <summary>舌の先の位置です。ワールド座標です。</summary>
        public Vector3 TongueTip { get; private set; }

        private void Awake()
        {
            _teethMesh = MouthMeshes.CreateTeeth();
            _gumMesh = MouthMeshes.CreateGums();
            _skinMesh = CreateTubeMesh("Mouth Skin", LipRows + CavityRows, Sides);
            MarkCavityInUvs(_skinMesh);
            _tongueMesh = CreateTubeMesh("Tongue", TongueRows, TongueSides);

            AddPart("Skin", _skinMesh, _fleshMaterial, transform);
            AddPart("Tongue", _tongueMesh, _tongueMaterial, transform);
            _upperJaw = CreateJaw("Upper Jaw", heightSign: 1f);
            _lowerJaw = CreateJaw("Lower Jaw", heightSign: -1f);
        }

        private void LateUpdate()
        {
            RebuildShape();
        }

        private void OnDestroy()
        {
            Destroy(_teethMesh);
            Destroy(_gumMesh);
            Destroy(_skinMesh);
            Destroy(_tongueMesh);
        }

        /// <summary>
        /// いまの値で、形と暗さを作り直します。
        /// </summary>
        /// <remarks>毎フレーム自動で呼びます。撮影のように、同じフレームで値を変えて描くときだけ、外から呼びます。</remarks>
        public void RebuildShape()
        {
            float jawRadians = JawDegrees * Mathf.Deg2Rad * Mathf.Clamp01(Open);
            PoseJaw(_upperJaw, jawRadians, heightSign: 1f);
            PoseJaw(_lowerJaw, jawRadians, heightSign: -1f);
            RebuildSkin(jawRadians);
            RebuildTongue(jawRadians);

            Shader.SetGlobalMatrix(WorldToMouthId, transform.worldToLocalMatrix);
            Shader.SetGlobalFloat(MouthOpenId, Mathf.Clamp01(Open * 1.6f));
            Shader.SetGlobalFloat(InnerLightId, InnerLight);
            Shader.SetGlobalVector(LipOpeningId, new Vector4(GetLipHalfWidth(), GetLipGap(jawRadians) + 0.01f, 0f, 0f));
        }

        private Transform CreateJaw(string jawName, float heightSign)
        {
            Transform jaw = new GameObject(jawName).transform;
            jaw.SetParent(transform, worldPositionStays: false);
            jaw.localScale = new Vector3(1f, heightSign, 1f);
            AddPart("Teeth", _teethMesh, _toothMaterial, jaw);
            AddPart("Gums", _gumMesh, _gumMaterial, jaw);
            return jaw;
        }

        private static void PoseJaw(Transform jaw, float jawRadians, float heightSign)
        {
            Quaternion rotation = Quaternion.Euler(-jawRadians * Mathf.Rad2Deg * heightSign, 0f, 0f);
            var hinge = new Vector3(0f, 0f, HingeZ);
            jaw.localRotation = rotation;
            jaw.localPosition = hinge - rotation * hinge;
        }

        private void RebuildSkin(float jawRadians)
        {
            _skinVertices.Clear();
            float gap = GetLipGap(jawRadians);
            for (int row = 0; row <= LipRows; row++)
            {
                float turn = Mathf.Lerp(215f, -70f, row / (float)LipRows) * Mathf.Deg2Rad;
                for (int side = 0; side < Sides; side++)
                {
                    _skinVertices.Add(GetLipPoint(side * 2f * Mathf.PI / Sides, turn, gap));
                }
            }

            for (int row = 1; row <= CavityRows; row++)
            {
                Vector3 section = GetCavitySection((row - 1) / (CavityRows - 1f));
                float opened = Mathf.Tan(jawRadians) * Mathf.Max(0f, section.x - HingeZ);
                float ridge = 0.012f * Mathf.Sin(section.x * 60f) * Mathf.InverseLerp(-0.9f, -0.3f, section.x);
                for (int side = 0; side < Sides; side++)
                {
                    float angle = side * 2f * Mathf.PI / Sides;
                    float x = SignedPower(Mathf.Cos(angle), 0.7f) * section.y;
                    float height = SignedPower(Mathf.Sin(angle), 0.7f);
                    float y = height * (section.z + opened + (height > 0f ? ridge : 0f));
                    _skinVertices.Add(new Vector3(x, y, section.x));
                }
            }

            UploadVertices(_skinMesh, _skinVertices);
        }

        private Vector3 GetLipPoint(float angle, float turn, float gap)
        {
            float across = Mathf.Cos(angle);
            float up = Mathf.Sin(angle);
            float steepness = Mathf.Pow(Mathf.Abs(up), 0.75f);
            float halfWidth = GetLipHalfWidth();
            bool isUpper = up >= 0f;

            // 上唇の真ん中のくぼみです。これがないと、ただの輪に見えます。
            float bow = isUpper ? Mathf.Exp(-Mathf.Pow(across / 0.13f, 2f)) : 0f;
            float fullness = isUpper ? 0.078f - 0.02f * bow : 0.1f;
            float thickness = Mathf.Lerp(0.026f, fullness, steepness) * Mathf.Lerp(1f, 1.25f, Pucker);
            float edge = (isUpper ? 1f : -1f) * steepness * (gap + 0.01f);
            float smile = 0.03f * Mathf.Abs(across) * Mathf.Abs(across) * (1f - Pucker);

            Vector2 outward = new Vector2(across * 0.55f, up).normalized;
            float away = thickness * (1f - Mathf.Cos(turn));
            float forward = thickness * 1.25f * Mathf.Sin(turn);
            float curveBack = -0.2f * across * across;
            return new Vector3(
                across * halfWidth + outward.x * away,
                edge + outward.y * away + smile,
                LipFrontZ + curveBack + forward + Pucker * 0.12f);
        }

        private float GetLipHalfWidth()
        {
            return Mathf.Lerp(0.47f, 0.2f, Pucker) * Mathf.Lerp(1f, 0.93f, Open);
        }

        private static float GetLipGap(float jawRadians)
        {
            return Mathf.Tan(jawRadians) * (LipFrontZ - HingeZ);
        }

        private static Vector3 GetCavitySection(float portion)
        {
            float position = portion * (CavityProfile.Length - 1);
            int index = Mathf.Min((int)position, CavityProfile.Length - 2);
            return Vector3.Lerp(CavityProfile[index], CavityProfile[index + 1], position - index);
        }

        private void RebuildTongue(float jawRadians)
        {
            _tongueVertices.Clear();
            float length = Mathf.Lerp(0.92f, 2.3f, TongueOut);
            float step = length / TongueRows;
            var position = new Vector3(0f, -0.15f, HingeZ + 0.12f);
            float breath = 0.012f * Mathf.Sin(Time.time * 2.3f);

            for (int row = 0; row <= TongueRows; row++)
            {
                float along = row / (float)TongueRows;
                float pitch = -jawRadians * 0.85f + 0.12f * Mathf.Cos(along * Mathf.PI) + TongueCurl * along * along * 2f;
                var direction = new Vector3(0f, Mathf.Sin(pitch), Mathf.Cos(pitch));
                var up = new Vector3(0f, Mathf.Cos(pitch), -Mathf.Sin(pitch));
                float round = Mathf.Sqrt(Mathf.Clamp01(1f - Mathf.Pow(along, 5f)));
                float halfWidth = Mathf.Lerp(0.33f, 0.27f, along) * round + 0.002f;
                float halfHeight = Mathf.Lerp(0.1f, 0.05f, along) * round + 0.002f;
                for (int side = 0; side < TongueSides; side++)
                {
                    float angle = side * 2f * Mathf.PI / TongueSides;
                    float across = Mathf.Cos(angle);
                    float groove = Mathf.Sin(angle) > 0f ? 0.035f * Mathf.Exp(-Mathf.Pow(across / 0.22f, 2f)) * round : 0f;
                    float height = Mathf.Sin(angle) * halfHeight - groove + breath * along;
                    _tongueVertices.Add(position + Vector3.right * (across * halfWidth) + up * height);
                }

                TongueTip = transform.TransformPoint(position);
                position += direction * step;
            }

            UploadVertices(_tongueMesh, _tongueVertices);
        }

        private static Mesh CreateTubeMesh(string meshName, int segments, int sides)
        {
            var triangles = new List<int>();
            MouthMeshes.AddTubeTriangles(triangles, firstVertex: 0, segments, sides);
            var mesh = new Mesh { name = meshName };
            mesh.MarkDynamic();
            mesh.SetVertices(new Vector3[(segments + 1) * sides]);
            mesh.SetTriangles(triangles, 0);
            return mesh;
        }

        // 閉じると筒は唇より広いので、シェーダーが筒だけを隠せるように、唇で 0、筒で 1 の印を付けます。
        private static void MarkCavityInUvs(Mesh skin)
        {
            var uvs = new List<Vector2>();
            for (int row = 0; row <= LipRows + CavityRows; row++)
            {
                for (int side = 0; side < Sides; side++)
                {
                    uvs.Add(new Vector2(row > LipRows ? 1f : 0f, 0f));
                }
            }

            skin.SetUVs(0, uvs);
        }

        private static void UploadVertices(Mesh mesh, List<Vector3> vertices)
        {
            mesh.SetVertices(vertices);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
        }

        private static void AddPart(string partName, Mesh mesh, Material material, Transform parent)
        {
            var part = new GameObject(partName);
            part.transform.SetParent(parent, worldPositionStays: false);
            part.AddComponent<MeshFilter>().sharedMesh = mesh;
            MeshRenderer partRenderer = part.AddComponent<MeshRenderer>();
            partRenderer.sharedMaterial = material;

            // 口の影が村に落ちると、口の中から見た村が真っ暗になります。
            partRenderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        private static float SignedPower(float value, float power)
        {
            return Mathf.Sign(value) * Mathf.Pow(Mathf.Abs(value), power);
        }
    }
}
