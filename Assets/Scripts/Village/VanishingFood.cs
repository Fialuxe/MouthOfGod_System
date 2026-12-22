using System.Collections.Generic;
using UnityEngine;

namespace MouthOfGod.Village
{
    /// <summary>付けた食べ物を小さくして、最後に消します。火で燃えるときは、先に黒く焦がします。</summary>
    sealed class VanishingFood : MonoBehaviour
    {
        const float CharUntil = 0.55f; // この割合までに焦げきり、そのあと小さくなります
        static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");
        static readonly int GltfBaseColorId = Shader.PropertyToID("baseColorFactor"); // glTFast のシェーダーの色の名前です
        static readonly Color CharColor = new Color(0.045f, 0.035f, 0.03f);

        struct Surface
        {
            public Renderer Renderer;
            public int Index;
            public int ColorId;
            public Color Color;
        }

        readonly List<Surface> _surfaces = new List<Surface>();
        MaterialPropertyBlock _block;
        Vector3 _scale;
        float _time;

        /// <summary>消えるまでの秒数です。付けた直後に決めます。</summary>
        public float Seconds { get; set; } = 1f;

        /// <summary><see langword="true"/> なら、小さくなる前に黒く焦げます。</summary>
        public bool Chars { get; set; }

        void Start()
        {
            _scale = transform.localScale;
            if (!Chars) return;
            _block = new MaterialPropertyBlock();
            foreach (var surface in GetComponentsInChildren<Renderer>())
            {
                var materials = surface.sharedMaterials;
                for (var i = 0; i < materials.Length; i++)
                {
                    var id = ColorIdOf(materials[i]);
                    if (id != 0) _surfaces.Add(new Surface { Renderer = surface, Index = i, ColorId = id, Color = materials[i].GetColor(id) });
                }
            }
        }

        void Update()
        {
            _time += Time.deltaTime;
            var progress = Seconds > 0f ? Mathf.Clamp01(_time / Seconds) : 1f;
            if (Chars)
            {
                Char(Mathf.Clamp01(progress / CharUntil));
                transform.localScale = _scale * (1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(CharUntil, 1f, progress)));
            }
            else
            {
                transform.localScale = _scale * (1f - progress);
            }
            if (progress >= 1f) Destroy(gameObject);
        }

        void Char(float amount)
        {
            foreach (var surface in _surfaces)
            {
                if (surface.Renderer == null) continue;
                surface.Renderer.GetPropertyBlock(_block, surface.Index);
                _block.SetColor(surface.ColorId, Color.Lerp(surface.Color, CharColor, amount));
                surface.Renderer.SetPropertyBlock(_block, surface.Index);
            }
        }

        static int ColorIdOf(Material material)
        {
            if (material == null) return 0;
            if (material.HasProperty(BaseColorId)) return BaseColorId;
            return material.HasProperty(GltfBaseColorId) ? GltfBaseColorId : 0;
        }
    }
}
