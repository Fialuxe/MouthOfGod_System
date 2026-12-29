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
        [Tooltip("助かった村人の足もとに出す演出です。一度だけ出て、終わると自分で消える物にします（粒なら Main の Stop Action を Destroy にします）。空なら出しません。")]
        [SerializeField] GameObject helpedVillagerVisualEffect;

        [Tooltip("欲しい物が届いて、ステップが済んだときに鳴らす短い音です。空なら鳴らしません。")]
        [SerializeField] AudioClip requestFulfilledSound;

        [Header("頼まれていない物が届いたとき")]
        [Tooltip("食べ物が消えるだけのときに、その位置に一度だけ出す演出です。村人から遠い所に落ちたとき、だれも頼んでいない練習のとき、失敗の見せ方が「倒れる」だけのときに出ます。失敗に見えないよう、控えめな物にします。空なら出しません。")]
        [SerializeField] GameObject wrongFoodVisualEffect;

        [Tooltip("失敗の見せ方が「パーティクル」のときに、食べ物の位置に一度だけ出す演出です。終わると自分で消える物にします。空なら出しません。")]
        [SerializeField] GameObject wrongFoodParticles;

        [Tooltip("失敗の見せ方が「火」のときに、食べ物の位置で燃える火です。燃え尽きると自分で消える物にします（WrongFoodFire 付き）。空なら出しません。")]
        [SerializeField] GameObject wrongFoodFire;

        [Tooltip("失敗の見せ方が「火」のときに、食べ物が黒く焦げて燃え尽きるまでの秒数です。火の Prefab の燃える長さに合わせます。")]
        [SerializeField, Min(0f)] float burnSeconds = 2.6f;

        [Tooltip("大きい食べ物に合わせて、火を横に広げる倍率の上限です。1 で、火の Prefab のままの幅です。")]
        [SerializeField, Min(1f)] float maxFireWidthScale = 1.7f;

        [Tooltip("大きい食べ物に合わせて、火を高くする倍率の上限です。1 で約 15 cm、1.3 で約 20 cm です。大きくすると、となりの村人と絵馬が隠れます。")]
        [SerializeField, Min(1f)] float maxFireHeightScale = 1.3f;

        [Tooltip("大きい食べ物に合わせて、墨（パーティクル）を大きくする倍率の上限です。1 で、墨の Prefab のままの大きさです。")]
        [SerializeField, Min(1f)] float maxParticlesScale = 1.3f;

        [Tooltip("食べ物が燃える音です。火と同時に鳴ります。空なら鳴らしません。")]
        [SerializeField] AudioClip burnSound;

        [Tooltip("燃える音の大きさです（0〜1）。")]
        [SerializeField, Range(0f, 1f)] float burnVolume = 0.5f;

        [Header("村人が倒れるとき")]
        [Tooltip("違う物が届いてから、村人が倒れ始めるまでの秒数です。0 より大きくすると、火のあとに村人へ目が移ります。")]
        [SerializeField, Min(0f)] float collapseDelaySeconds = 0.4f;

        [Tooltip("膝をつく音と、倒れる音です。倒れる動きと同時に鳴り始めます。動き（Villager_Collapse.anim）の時刻に合わせた音を入れます。空なら鳴らしません。")]
        [SerializeField] AudioClip collapseSound;

        [Tooltip("倒れる音の大きさです（0〜1）。")]
        [SerializeField, Range(0f, 1f)] float collapseVolume = 0.6f;

        [Header("倒れる村人の絵馬が割れるとき")]
        [Tooltip("違う物が届いてから、絵馬が割れるまでの秒数です。")]
        [SerializeField, Min(0f)] float plaqueBreakDelaySeconds = 0.2f;

        [Tooltip("割れた絵馬が、落ちる前に止まっている秒数です。長くすると、割れたことが映像で分かりやすくなります。")]
        [SerializeField, Min(0f)] float plaqueHoldSeconds = 0.6f;

        [Tooltip("割れた絵馬が、地面に落ちるまでの秒数です。")]
        [SerializeField, Min(0.01f)] float plaqueFallSeconds = 0.5f;

        [Tooltip("割れた絵馬が、地面に残る秒数です。")]
        [SerializeField, Min(0f)] float plaqueRestSeconds = 1.5f;

        [Tooltip("絵馬が割れる音です。空なら鳴らしません。")]
        [SerializeField] AudioClip plaqueBreakSound;

        [Tooltip("絵馬が割れる音の大きさです（0〜1）。")]
        [SerializeField, Range(0f, 1f)] float plaqueBreakVolume = 0.8f;

        [Header("頼まれていない物が届いたときの音")]
        [Tooltip("頼まれていない物が届いたときに鳴らす、がっかりした音です。届くたびに、この中から 1 つを選びます。空なら鳴らしません。")]
        [SerializeField] AudioClip[] wrongFoodSounds;

        [Header("ステップが済んで、物が出てくるとき")]
        [Tooltip("新しく出てきた物の場所に、一度だけ出す演出です。空なら出しません。")]
        [SerializeField] GameObject stepItemVisualEffect;

        [Tooltip("Step Item Visual Effect の大きさの倍率です。1 で、演出の Prefab のままの大きさになります。")]
        [SerializeField, Min(0f)] float stepItemVisualEffectScale = 2.5f;

        [Header("音")]
        [Tooltip("欲しい物が届いた音と、がっかりした音の大きさです（0〜1）。1 で、音の素材のままの大きさになります。")]
        [SerializeField, Range(0f, 1f)] float volume = 0.6f;

        public GameObject HelpedVillagerVisualEffect => helpedVillagerVisualEffect;
        public AudioClip RequestFulfilledSound => requestFulfilledSound;
        public GameObject WrongFoodVisualEffect => wrongFoodVisualEffect;
        public GameObject WrongFoodParticles => wrongFoodParticles;
        public GameObject WrongFoodFire => wrongFoodFire;
        public float BurnSeconds => burnSeconds;
        public float MaxFireWidthScale => maxFireWidthScale;
        public float MaxFireHeightScale => maxFireHeightScale;
        public float MaxParticlesScale => maxParticlesScale;
        public AudioClip BurnSound => burnSound;
        public float BurnVolume => burnVolume;
        public float CollapseDelaySeconds => collapseDelaySeconds;
        public AudioClip CollapseSound => collapseSound;
        public float CollapseVolume => collapseVolume;
        public float PlaqueBreakDelaySeconds => plaqueBreakDelaySeconds;
        public float PlaqueHoldSeconds => plaqueHoldSeconds;
        public float PlaqueFallSeconds => plaqueFallSeconds;
        public float PlaqueRestSeconds => plaqueRestSeconds;
        public AudioClip PlaqueBreakSound => plaqueBreakSound;
        public float PlaqueBreakVolume => plaqueBreakVolume;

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
