using UnityEngine;

namespace MouthOfGod.Village
{
    /// <summary>
    /// 物が届いたときと、ステップが済んで物が出てくるときに使う、演出と音の組です。
    /// </summary>
    /// <remarks>
    /// <para>
    /// アセットは Assets/Data/DeliveryReactions.asset の 1 つだけです。
    /// 各フィールドの <see cref="DeliveryFx"/> がつなぎます。
    /// </para>
    /// <para>
    /// <see cref="DeliveryZone"/> と <see cref="PopInEffect"/> は、この組を直接持ちません。
    /// 同じフィールドの <see cref="DeliveryFx"/> から借ります。
    /// </para>
    /// </remarks>
    [CreateAssetMenu(fileName = "DeliveryReactions", menuName = "MouthOfGod/Village/Delivery Reactions")]
    public sealed class DeliveryReactions : ScriptableObject
    {
        [Header("欲しい物が届いたとき")]
        [Tooltip("助かった村人の頭の上に出す演出です。一度だけ出て、終わると自分で消える物にします（粒なら Main の Stop Action を Destroy にします）。空なら出しません。")]
        [SerializeField] GameObject helpedVillagerVisualEffect;

        [Tooltip("欲しい物が届いて、ステップが済んだときに鳴らす短い音です。空なら鳴らしません。")]
        [SerializeField] AudioClip requestFulfilledSound;

        [Header("頼まれていない物が届いたとき")]
        [Tooltip("失敗の見せ方が「倒れる」だけのときに、食べ物の位置に一度だけ出す演出です。村人の動きの邪魔をしないよう、控えめな物にします。空なら出しません。")]
        [SerializeField] GameObject wrongFoodVisualEffect;

        [Tooltip("失敗の見せ方が「パーティクル」のときに、食べ物の位置に一度だけ出す演出です。終わると自分で消える物にします。空なら出しません。")]
        [SerializeField] GameObject wrongFoodParticles;

        [Tooltip("失敗の見せ方が「火」のときに、食べ物の位置で燃える火です。燃え尽きると自分で消える物にします（WrongFoodFire 付き）。空なら出しません。")]
        [SerializeField] GameObject wrongFoodFire;

        [Tooltip("失敗の見せ方が「火」のときに、食べ物が黒く焦げて燃え尽きるまでの秒数です。火の Prefab の燃える長さに合わせます。")]
        [SerializeField, Min(0f)] float burnSeconds = 2.6f;

        [Tooltip("頼まれていない物が届いたときに鳴らす、がっかりした音です。届くたびに、この中から 1 つを選びます。空なら鳴らしません。")]
        [SerializeField] AudioClip[] wrongFoodSounds;

        [Header("ステップが済んで、物が出てくるとき")]
        [Tooltip("新しく出てきた物の場所に、一度だけ出す演出です。空なら出しません。")]
        [SerializeField] GameObject stepItemVisualEffect;

        [Tooltip("Step Item Visual Effect の大きさの倍率です。村人の頭の上の演出より目立たせるため、1 より大きくします。")]
        [SerializeField, Min(0f)] float stepItemVisualEffectScale = 2.5f;

        [Header("音")]
        [Tooltip("上の 2 つの音の大きさです（0〜1）。1 で、音の素材のままの大きさになります。")]
        [SerializeField, Range(0f, 1f)] float volume = 0.6f;

        public GameObject HelpedVillagerVisualEffect => helpedVillagerVisualEffect;
        public AudioClip RequestFulfilledSound => requestFulfilledSound;
        public GameObject WrongFoodVisualEffect => wrongFoodVisualEffect;
        public GameObject WrongFoodParticles => wrongFoodParticles;
        public GameObject WrongFoodFire => wrongFoodFire;
        public float BurnSeconds => burnSeconds;

        int _lastWrongFoodSoundIndex = -1;
        public GameObject StepItemVisualEffect => stepItemVisualEffect;
        public float StepItemVisualEffectScale => stepItemVisualEffectScale;
        public float Volume => volume;

        /// <summary>間違った物が届いたときの音を 1 つ選びます。</summary>
        /// <remarks>2 つ以上あるときは、直前と同じ音を続けて選びません。</remarks>
        /// <returns>選んだ音です。1 つも入れていなければ <see langword="null"/> です。</returns>
        public AudioClip PickWrongFoodSound()
        {
            if (wrongFoodSounds == null || wrongFoodSounds.Length == 0) return null;
            int index = Random.Range(0, wrongFoodSounds.Length);
            if (wrongFoodSounds.Length > 1 && index == _lastWrongFoodSoundIndex)
                index = (index + 1 + Random.Range(0, wrongFoodSounds.Length - 1)) % wrongFoodSounds.Length;
            _lastWrongFoodSoundIndex = index;
            return wrongFoodSounds[index];
        }
    }
}
