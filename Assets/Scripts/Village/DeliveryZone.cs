using System.Collections;
using MouthOfGod.Core;
using UnityEngine;

namespace MouthOfGod.Village
{
    /// <summary>
    /// 食べ物が落ちる場所です。
    /// 食べ物が入り、困っている村人の近くに落ちていると、そのフィールドの <see cref="IFieldRequests.Receive"/> を呼びます。
    /// </summary>
    /// <remarks>
    /// <para>
    /// Trigger の Collider と一緒に付けます。
    /// 欲しがっていた物かどうかは、フィールドが決めます。ここでは決めません。
    /// 食べ物は Core の <see cref="IFoodItem"/> として読みます。
    /// そのため、Food のコードには依存しません。
    /// </para>
    /// <para>
    /// 飛んでいる間は、届いたことにしません。
    /// 奥のフィールドへ飛ばした食べ物が、上を通っただけのフィールドに届かないようにするためです。
    /// 1 つの食べ物は 1 回しか届けません。
    /// 届いたあとに残した物が、もう一度入っても数えません。
    /// </para>
    /// <para>
    /// 落ちてすぐには判定せず、<c>judgeDelaySeconds</c> だけ待ちます。
    /// その間に、体験者は何を届けたかを目で確かめられます。
    /// 落ちた所が、困っている村人から <c>acceptRadiusMeters</c> より遠いときは、届いたことにしません。
    /// フィールドの中でも、村人から離れた所では受け入れないためです。
    /// そのときは失敗ではないので、火も墨も出さず、控えめな演出で消します。
    /// 判定のあと、欲しがっていた物は消します。
    /// それ以外は、演出を出して小さくしながら消します。
    /// フィールドが <see cref="FieldStages"/> なら、落ちた位置も渡します。
    /// 頼まれていない物のときに、いちばん近い村人が反応するためです。
    /// どちらも Inspector で変えられます。
    /// </para>
    /// </remarks>
    [RequireComponent(typeof(Collider))]
    public sealed class DeliveryZone : MonoBehaviour
    {
        // 演出の Prefab は、幅がこの値（メートル）までの食べ物に合う大きさで作っています。
        const float EffectFitsWidth = 0.09f;

        [Tooltip("届けるフィールドの ID です（village など）。空なら、親にあるフィールド（FieldStages）に届けます。")]
        [SerializeField] string fieldId = "";

        [Tooltip("食べ物がこの中に落ちてから、判定するまでの秒数です。この間、食べ物は落ちたまま見えています。0 ならすぐ判定します。")]
        [SerializeField, Min(0f)] float judgeDelaySeconds = 1f;

        [Tooltip("困っている村人から、この距離（メートル）より近い所に落ちた食べ物だけを、届いたことにします。水平の距離で測ります。0 なら、フィールドのどこでも届いたことにします。")]
        [SerializeField, Min(0f)] float acceptRadiusMeters = 0.2f;

        [Tooltip("頼まれた物が届いたら、その食べ物を消します。")]
        [SerializeField] bool consumeRequested = true;

        [Tooltip("頼まれていない物が届いたら、その食べ物をすぐ消します。同じ物の 2 つ目や、よそのフィールドの物がそうです。Vanish Others より先に効きます。")]
        [SerializeField] bool consumeOthers;

        [Tooltip("頼まれていない物が届いたら、演出を出して、だんだん小さくして消します。どの演出を出すかは、失敗の見せ方（WrongFoodReactions）で決まります。外すと、フィールドに残ります。")]
        [SerializeField] bool vanishOthers = true;

        [Tooltip("Vanish Others で、小さくなって消えるまでの秒数です。火で燃えるときは、DeliveryReactions の Burn Seconds を使います。0 なら次のフレームで消えます。")]
        [SerializeField, Min(0f)] float vanishSeconds = 1f;


        void Reset()
        {
            foreach (var collider in GetComponents<Collider>()) collider.isTrigger = true;
        }

        void OnTriggerEnter(Collider other) => Deliver(other);

        // 飛びながら入った食べ物は、中で落ちたときに届けます。
        void OnTriggerStay(Collider other)
        {
            if (other.attachedRigidbody != null) Deliver(other);
        }

        /// <summary>
        /// 入った物が食べ物なら、フィールドに届けます。
        /// 判定は <c>judgeDelaySeconds</c> のあとに行います。
        /// </summary>
        /// <param name="other">入った物の部品です。食べ物の子でもかまいません。</param>
        /// <returns>
        /// 届けたときは <see langword="true"/> を返します。
        /// 食べ物でない・まだ飛んでいる・もう届けた・届け先が見つからないときは <see langword="false"/> を返します。
        /// </returns>
        /// <remarks>
        /// Play 中でないときは、待たずにすぐ判定します。
        /// コルーチンが動かないためです。
        /// </remarks>
        public bool Deliver(Component other)
        {
            var item = other.GetComponentInParent<IFoodItem>();
            var component = item as Component;
            if (component == null || item.IsFlying) return false;

            var food = component.gameObject;
            if (food.TryGetComponent<DeliveredMark>(out _)) return false;

            var field = ResolveField();
            if (field == null)
            {
                Debug.LogWarning($"[DeliveryZone] 届け先のフィールドが見つからない（Field Id: 「{fieldId}」）。食べ物は届けない", this);
                return false;
            }

            food.AddComponent<DeliveredMark>(); // 待っている間に、もう一度入っても数えないようにします
            if (judgeDelaySeconds > 0f && Application.isPlaying) StartCoroutine(JudgeLater(food, item, field));
            else Judge(food, item, field);
            return true;
        }

        IEnumerator JudgeLater(GameObject food, IFoodItem item, IFieldRequests field)
        {
            yield return new WaitForSeconds(judgeDelaySeconds);
            if (food != null) Judge(food, item, field); // 待っている間に片付けられた食べ物は、判定しません
        }

        void Judge(GameObject food, IFoodItem item, IFieldRequests field)
        {
            if (!IsNearWorriedVillager(food.transform.position, field))
            {
                if (Application.isPlaying) Vanish(food, WrongFoodReaction.None);
                else DestroyImmediate(food);
                return;
            }

            var kind = field is FieldStages stages
                ? stages.Receive(item.Kind, food.transform.position)
                : field.Receive(item.Kind);
            if (kind == DeliveryKind.Requested ? consumeRequested : consumeOthers)
            {
                if (Application.isPlaying) Destroy(food);
                else DestroyImmediate(food);
            }
            else if (vanishOthers && Application.isPlaying)
            {
                Vanish(food, WrongFoodReactions.Current);
            }
        }

        // 困っている村人のうち、いちばん近い人までの水平の距離が、acceptRadiusMeters 以内かを返します。
        bool IsNearWorriedVillager(Vector3 position, IFieldRequests field)
        {
            if (acceptRadiusMeters <= 0f) return true;

            var fieldRoot = field as Component;
            if (fieldRoot == null) return true; // 村人を探せないときは、これまでどおり受け入れます

            foreach (var mood in fieldRoot.GetComponentsInChildren<VillagerMood>())
            {
                if (!mood.IsWorried) continue;
                Vector3 offset = mood.transform.position - position;
                offset.y = 0f;
                if (offset.sqrMagnitude <= acceptRadiusMeters * acceptRadiusMeters) return true;
            }
            return false;
        }

        void Vanish(GameObject food, WrongFoodReaction reaction)
        {
            var fx = DeliveryFx.Of(this);
            var reactions = fx != null ? fx.Reactions : null;
            var burns = reactions != null && reactions.WrongFoodFire != null && reaction.HasFlag(WrongFoodReaction.Fire);
            if (reactions != null)
            {
                var particles = reaction.HasFlag(WrongFoodReaction.Particles);
                if (particles) Emit(reactions.WrongFoodParticles, food, fx, reactions.MaxParticlesScale, reactions.MaxParticlesScale);
                if (burns)
                {
                    Emit(reactions.WrongFoodFire, food, fx, reactions.MaxFireWidthScale, reactions.MaxFireHeightScale);
                    fx.PlaySound(reactions.BurnSound, reactions.BurnVolume);
                }
                if (!particles && !burns) Emit(reactions.WrongFoodVisualEffect, food, fx, maxWidthScale: 1f, maxHeightScale: 1f);
            }

            var vanishing = food.AddComponent<VanishingFood>();
            vanishing.Seconds = burns ? reactions.BurnSeconds : vanishSeconds;
            vanishing.Chars = burns;
        }

        static void Emit(GameObject effect, GameObject food, DeliveryFx fx, float maxWidthScale, float maxHeightScale)
        {
            if (effect == null) return;
            // 食べ物が地面に触れている高さに置きます。墨のしみと焦げ跡を、地面に付けるためです。
            var position = food.transform.position;
            var width = 0f;
            foreach (var collider in food.GetComponentsInChildren<Collider>())
            {
                if (collider.isTrigger) continue;
                var bounds = collider.bounds;
                position.y = Mathf.Min(position.y, bounds.min.y);
                width = Mathf.Max(width, bounds.size.x, bounds.size.z);
            }
            // かぼちゃや牛のような大きい物の陰に、火が隠れないようにします。
            // 高さは幅より控えめに伸ばします。同じだけ伸ばすと、となりの村人と絵馬が隠れます。
            var fit = width / EffectFitsWidth;
            var widthScale = Mathf.Clamp(fit, 1f, maxWidthScale);
            var heightScale = Mathf.Clamp(fit, 1f, maxHeightScale);
            var emitted = Instantiate(effect, position, Quaternion.identity, fx.FxParent).transform;
            emitted.localScale = Vector3.Scale(emitted.localScale, new Vector3(widthScale, heightScale, widthScale));
        }

        IFieldRequests ResolveField()
            => string.IsNullOrEmpty(fieldId) ? GetComponentInParent<IFieldRequests>() : Fields.Find(new FieldId(fieldId));

        // 届けた食べ物に付ける印です。同じ食べ物を 2 回届けないために使います。
        sealed class DeliveredMark : MonoBehaviour { }
    }
}
