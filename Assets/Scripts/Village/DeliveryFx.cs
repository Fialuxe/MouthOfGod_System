using MouthOfGod.Core;
using UnityEngine;
using UnityEngine.Events;

namespace MouthOfGod.Village
{
    /// <summary>
    /// 物が届いたときの、フィールドの標準の反応を出します。
    /// <see cref="FieldStages"/> と同じ物に付けます。
    /// </summary>
    /// <remarks>
    /// <para>
    /// 欲しい物が届くと、助かった村人の足もとに演出を出して音を鳴らします。
    /// 頼まれていない物が届くと、がっかりした音を鳴らします。
    /// 村人を倒すのは <see cref="FieldStages"/> で、ここでは村人を動かしません。
    /// </para>
    /// <para>
    /// 演出と音は <see cref="DeliveryReactions"/> のアセットにまとめてあります。
    /// 同じフィールドの <see cref="DeliveryZone"/> と <see cref="PopInEffect"/> も、ここから借ります。
    /// </para>
    /// <para>
    /// フィールドごとの反応を足すときは、On Requested と On Missed につなぎます。
    /// </para>
    /// </remarks>
    public sealed class DeliveryFx : MonoBehaviour
    {
        [Tooltip("演出と音の組です。Assets/Data/DeliveryReactions.asset をつなぎます。空だと Play の始めにエラーを出し、演出も音も出ません。")]
        [SerializeField] DeliveryReactions reactions;

        [Tooltip("欲しい物が届いて、ステップが済んだときに、ほかに呼ぶものです。フィールドごとの演出をつなぎます。")]
        [SerializeField] UnityEvent onRequested = new UnityEvent();

        [Tooltip("頼まれていない物が届いたときに、ほかに呼ぶものです。フィールドごとの演出をつなぎます。")]
        [SerializeField] UnityEvent onMissed = new UnityEvent();

        [Tooltip("このフィールドの演出を、この物の子として出します。空なら、シーンの直下に出します。")]
        [SerializeField] Transform fxParent;

        FieldStages _stages;
        AudioSource _audio;

        /// <summary>このフィールドの演出と音の組です。</summary>
        /// <value>Inspector で空のときは <see langword="null"/> です。</value>
        public DeliveryReactions Reactions => reactions;

        /// <summary>このフィールドの演出を置く親です。</summary>
        /// <value><see langword="null"/> のときは、シーンの直下に置きます。</value>
        public Transform FxParent => fxParent;

        /// <summary>
        /// <paramref name="from"/> が属するフィールドの <see cref="DeliveryFx"/> を返します。
        /// </summary>
        /// <param name="from">フィールドの中にある部品です。<see langword="null"/> でもかまいません。</param>
        /// <returns>
        /// 親をたどって見つけた <see cref="DeliveryFx"/> です。
        /// 見つからないときや、<paramref name="from"/> が <see langword="null"/> のときは <see langword="null"/> を返します。
        /// </returns>
        public static DeliveryFx Of(Component from) => from != null ? from.GetComponentInParent<DeliveryFx>() : null;

        /// <summary>このフィールドの音として、一度だけ鳴らします。</summary>
        /// <param name="clip">鳴らす音です。<see langword="null"/> なら何もしません。</param>
        /// <param name="volume">音の大きさです（0〜1）。</param>
        public void PlaySound(AudioClip clip, float volume)
        {
            if (clip != null && _audio != null)
            {
                _audio.PlayOneShot(clip, volume);
            }
        }

        void Awake()
        {
            if (reactions == null) Debug.LogError($"[DeliveryFx] {name}: 演出と音の組（Reactions）が空です。", this);
            // 2D の音にします。ミニチュアは小さいので、3D だと聞く位置しだいで聞こえないことがあります。
            _audio = gameObject.AddComponent<AudioSource>();
            _audio.playOnAwake = false;
            _audio.spatialBlend = 0f;
        }

        void OnEnable()
        {
            _stages = GetComponent<FieldStages>();
            if (_stages == null) return;
            _stages.StepDone += OnStepDone;
            _stages.Received += OnReceived;
        }

        void OnDisable()
        {
            if (_stages == null) return;
            _stages.StepDone -= OnStepDone;
            _stages.Received -= OnReceived;
        }

        void OnStepDone(FieldStep step)
        {
            if (reactions != null && reactions.HelpedVillagerVisualEffect != null)
            {
                var any = false;
                foreach (var mood in step.Helped)
                {
                    if (mood == null) continue;
                    Burst(mood.transform.position);
                    any = true;
                }
                if (!any) Burst(step.transform.position);
            }
            Play(reactions != null ? reactions.RequestFulfilledSound : null);
            onRequested.Invoke();
        }

        void OnReceived(Delivered delivered)
        {
            if (delivered.Kind == DeliveryKind.Requested) return; // 喜ぶ反応は OnStepDone で出します
            if (WrongFoodReactions.Current == WrongFoodReaction.None) return; // 試しに作った物を、失敗の音で責めないようにします
            Play(reactions != null ? reactions.PickWrongFoodSound() : null);
            onMissed.Invoke();
        }

        void Play(AudioClip clip)
        {
            if (clip != null) PlaySound(clip, reactions.Volume);
        }

        void Burst(Vector3 position) => Instantiate(reactions.HelpedVillagerVisualEffect, position, Quaternion.identity, fxParent);
    }
}
