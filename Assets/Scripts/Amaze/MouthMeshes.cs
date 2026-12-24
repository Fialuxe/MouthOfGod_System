using System.Collections.Generic;
using UnityEngine;

namespace MouthOfGod.Amaze
{
    /// <summary>
    /// 神の口のうち、形が変わらない部品（歯と歯ぐき）のメッシュを作ります。
    /// </summary>
    /// <remarks>
    /// 口の座標は、幅がおよそ 1、前歯が z = 0、のどが負の z です。
    /// 上あごの形で作るので、下あごは上下を反転して使います。
    /// </remarks>
    public static class MouthMeshes
    {
        /// <summary>歯の根元の高さです。閉じたとき、上下の歯は y = 0 で合わさります。</summary>
        public const float GumHeight = 0.17f;

        private const float ArchHalfWidth = 0.43f;
        private const float ArchDepth = 0.52f;
        private const float ArchHalfDegrees = 80f;
        private const int ToothCount = 14;
        private const int ToothSides = 16;
        private const int ToothRows = 9;
        private const int GumSides = 14;
        private const int GumRowsPerTooth = 8;

        // 前歯から奥歯への幅の比です。犬歯を細くすると、歯並びに見えます。
        private static readonly float[] ToothWidthRatios = { 1.25f, 0.95f, 0.85f, 0.95f, 1f, 1.2f, 1.25f };

        /// <summary>歯列の上の点を返します。</summary>
        /// <param name="degrees">前歯の真ん中を 0 とした角度です。右が正です。</param>
        /// <returns>口の座標での位置です。y は 0 です。</returns>
        public static Vector3 GetArchPoint(float degrees)
        {
            float radians = degrees * Mathf.Deg2Rad;
            return new Vector3(ArchHalfWidth * Mathf.Sin(radians), 0f, ArchDepth * (Mathf.Cos(radians) - 1f));
        }

        /// <summary>片あご分の歯を、1 つのメッシュにして返します。</summary>
        /// <returns>新しいメッシュです。使い終わったら、呼び出し側が破棄します。</returns>
        public static Mesh CreateTeeth()
        {
            var vertices = new List<Vector3>();
            var triangles = new List<int>();

            float totalRatio = 0f;
            foreach (float ratio in ToothWidthRatios)
            {
                totalRatio += ratio;
            }

            float edgeDegrees = 0f;
            for (int i = 0; i < ToothCount / 2; i++)
            {
                float widthDegrees = ArchHalfDegrees * ToothWidthRatios[i] / totalRatio;
                float middleDegrees = edgeDegrees + widthDegrees * 0.5f;
                edgeDegrees += widthDegrees;
                AddTooth(vertices, triangles, middleDegrees, widthDegrees, toothIndex: i);
                AddTooth(vertices, triangles, -middleDegrees, widthDegrees, toothIndex: i);
            }

            return CreateSmoothMesh("Teeth", vertices, triangles);
        }

        /// <summary>片あご分の歯ぐきを返します。</summary>
        /// <returns>新しいメッシュです。使い終わったら、呼び出し側が破棄します。</returns>
        public static Mesh CreateGums()
        {
            var vertices = new List<Vector3>();
            var triangles = new List<int>();
            int rows = ToothCount * GumRowsPerTooth;
            for (int row = 0; row <= rows; row++)
            {
                float degrees = Mathf.Lerp(-ArchHalfDegrees - 6f, ArchHalfDegrees + 6f, row / (float)rows);
                Vector3 center = GetArchPoint(degrees);
                Vector3 outward = GetArchNormal(degrees);
                float scallop = 0.012f * Mathf.Cos(degrees * Mathf.Deg2Rad * ToothCount * 2f);
                center.y = GumHeight + 0.045f + scallop;
                for (int side = 0; side < GumSides; side++)
                {
                    float angle = side * 2f * Mathf.PI / GumSides;
                    vertices.Add(center + outward * (0.085f * Mathf.Cos(angle)) + Vector3.up * (0.075f * Mathf.Sin(angle)));
                }
            }

            AddTubeTriangles(triangles, firstVertex: 0, rows, GumSides);
            return CreateSmoothMesh("Gums", vertices, triangles);
        }

        /// <summary>並んだ輪を、筒の面でつなぎます。</summary>
        /// <param name="triangles">面を末尾に足す先です。</param>
        /// <param name="firstVertex">最初の輪の、最初の頂点の番号です。</param>
        /// <param name="segments">輪と輪の間の数です。</param>
        /// <param name="sides">1 つの輪の頂点の数です。</param>
        public static void AddTubeTriangles(List<int> triangles, int firstVertex, int segments, int sides)
        {
            for (int row = 0; row < segments; row++)
            {
                for (int side = 0; side < sides; side++)
                {
                    int next = (side + 1) % sides;
                    int a = firstVertex + row * sides + side;
                    int b = firstVertex + row * sides + next;
                    int c = a + sides;
                    int d = b + sides;
                    triangles.Add(a);
                    triangles.Add(c);
                    triangles.Add(b);
                    triangles.Add(b);
                    triangles.Add(c);
                    triangles.Add(d);
                }
            }
        }

        private static Vector3 GetArchNormal(float degrees)
        {
            float radians = degrees * Mathf.Deg2Rad;
            return new Vector3(Mathf.Sin(radians) / ArchHalfWidth, 0f, Mathf.Cos(radians) / ArchDepth).normalized;
        }

        private static void AddTooth(
            List<Vector3> vertices,
            List<int> triangles,
            float middleDegrees,
            float widthDegrees,
            int toothIndex)
        {
            Vector3 middle = GetArchPoint(middleDegrees);
            Vector3 outward = GetArchNormal(middleDegrees);
            Vector3 along = Vector3.Cross(Vector3.up, outward);
            float halfWidth = Vector3.Distance(
                GetArchPoint(middleDegrees - widthDegrees * 0.5f),
                GetArchPoint(middleDegrees + widthDegrees * 0.5f)) * 0.49f;
            bool isMolar = toothIndex >= 4;
            float halfDepth = isMolar ? 0.062f : 0.036f;
            float tipDepth = isMolar ? 0.9f : 0.45f;
            float tipHeight = toothIndex == 2 ? -0.01f : toothIndex * 0.004f;

            int first = vertices.Count;
            for (int row = 0; row < ToothRows; row++)
            {
                // 根元から刃先へ進みます。最後の 2 段で丸くすぼめ、角を落とします。
                float down = row / (ToothRows - 1f);
                float round = Mathf.Sqrt(Mathf.Clamp01(1f - Mathf.Pow(down, 14f)));
                float width = halfWidth * Mathf.Lerp(0.84f, 1f, Mathf.Sin(down * Mathf.PI * 0.55f)) * Mathf.Lerp(0.78f, 1f, round);
                float depth = halfDepth * Mathf.Lerp(1f, tipDepth, down) * Mathf.Lerp(0.2f, 1f, round);
                float height = Mathf.Lerp(GumHeight + 0.04f, tipHeight, down);
                for (int side = 0; side < ToothSides; side++)
                {
                    float angle = side * 2f * Mathf.PI / ToothSides;
                    float x = SignedPower(Mathf.Cos(angle), 0.55f) * width;
                    float z = SignedPower(Mathf.Sin(angle), 0.55f) * depth;
                    vertices.Add(middle + along * x + outward * z + Vector3.up * height);
                }
            }

            AddTubeTriangles(triangles, first, ToothRows - 1, ToothSides);
            int tip = vertices.Count;
            vertices.Add(middle + Vector3.up * (tipHeight - 0.002f));
            int lastRow = first + (ToothRows - 1) * ToothSides;
            for (int side = 0; side < ToothSides; side++)
            {
                triangles.Add(lastRow + side);
                triangles.Add(tip);
                triangles.Add(lastRow + (side + 1) % ToothSides);
            }
        }

        private static float SignedPower(float value, float power)
        {
            return Mathf.Sign(value) * Mathf.Pow(Mathf.Abs(value), power);
        }

        private static Mesh CreateSmoothMesh(string meshName, List<Vector3> vertices, List<int> triangles)
        {
            var mesh = new Mesh { name = meshName };
            mesh.SetVertices(vertices);
            mesh.SetTriangles(triangles, 0);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            return mesh;
        }
    }
}
