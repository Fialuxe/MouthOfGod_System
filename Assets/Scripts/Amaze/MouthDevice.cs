using System;
using MouthOfGod.Core;
using UnityEngine;

namespace MouthOfGod.Amaze
{
    /// <summary>
    /// 実機のフォークの代わりに、噛んでいる間、食感を順に切り替える装置です。
    /// </summary>
    /// <remarks>
    /// <para>
    /// ゲームの残りは <see cref="IDevice"/> だけを見ます。
    /// そのため、この部品をリグの Device に入れるだけで、食べ物の生まれ方も届き方も本編と同じになります。
    /// </para>
    /// <para>
    /// 食感は、固い方から柔らかい方へ進み、端で折り返します。
    /// 実機の先が、膨らんでは縮む動きに合わせるためです。
    /// </para>
    /// </remarks>
    public sealed class MouthDevice : MonoBehaviour, IDevice
    {
        [SerializeField]
        [Tooltip("食感の ID を、固い方から並べます。食べ物の Births の texture と同じ文字にします。")]
        private string[] _textures =
        {
            "placeholder-a", "placeholder-b", "placeholder-c", "placeholder-d", "placeholder-e", "placeholder-f",
        };

        [SerializeField]
        [Tooltip("1 つの食感が続く秒数です。短くすると難しくなります。")]
        [Min(0.1f)]
        private float _secondsPerTexture = 0.85f;

        private int _index;
        private int _direction = 1;
        private float _changedAt;

        /// <inheritdoc/>
        public event Action<TextureId> TextureChanged;

        /// <inheritdoc/>
        public event Action<TextureId> Confirmed;

        /// <inheritdoc/>
        public event Action Bitten;

        /// <inheritdoc/>
        public TextureId Current { get; private set; }

        /// <summary>噛んでいる間は <see langword="true"/> です。</summary>
        public bool IsBiting { get; private set; }

        /// <summary>いまの食感の番号です。0 がいちばん固く、<see cref="TextureCount"/> - 1 がいちばん柔らかいです。</summary>
        public int TextureIndex => _index;

        /// <summary>食感の数です。</summary>
        public int TextureCount => _textures.Length;

        /// <summary>フォークの先の膨らみです。1 で満タン、0 で空です。</summary>
        public float Fullness => 1f - _index / Mathf.Max(1f, _textures.Length - 1f);

        private void Update()
        {
            if (IsBiting && Time.time - _changedAt >= _secondsPerTexture)
            {
                SwitchToNextTexture();
            }
        }

        /// <summary>噛み始めます。最初の食感は毎回変わるので、数を数えても当てられません。</summary>
        public void StartBiting()
        {
            if (IsBiting)
            {
                return;
            }

            IsBiting = true;
            _direction = UnityEngine.Random.value < 0.5f ? 1 : -1;
            Bitten?.Invoke();
            ChangeTexture(UnityEngine.Random.Range(0, _textures.Length));
        }

        /// <summary>噛むのをやめ、いまの食感で決めます。噛んでいなければ何もしません。</summary>
        public void ConfirmAndRelease()
        {
            if (!IsBiting)
            {
                return;
            }

            IsBiting = false;
            Confirmed?.Invoke(Current);
        }

        /// <summary>指定した食感で、すぐに決めます。映像の台本が使います。</summary>
        /// <param name="texture">決める食感です。</param>
        public void ConfirmSpecifiedTexture(TextureId texture)
        {
            Current = texture;
            Confirmed?.Invoke(texture);
        }

        private void SwitchToNextTexture()
        {
            int next = _index + _direction;
            if (next < 0 || next >= _textures.Length)
            {
                _direction = -_direction;
                next = _index + _direction;
            }

            ChangeTexture(next);
        }

        private void ChangeTexture(int index)
        {
            _index = index;
            _changedAt = Time.time;
            Current = new TextureId(_textures[index]);
            TextureChanged?.Invoke(Current);
        }
    }
}
