using System;
using System.Collections.Generic;
using MouthOfGod.Core;
using UnityEngine;

namespace MouthOfGod.Food
{
    /// <summary>
    /// デバイスで決定した食感から食べ物を引いて、口から生みます。
    /// </summary>
    /// <remarks>
    /// <para>
    /// 体験者のリグ（<see cref="PlayerRig"/>）の子に置きます。
    /// デバイスと口は、親のリグから受け取ります。Mock か実機かは知りません。
    /// </para>
    /// <para>
    /// フォークを口に入れたまま決定すると、食べ物はすぐには生まれません。
    /// フォークを口から抜いたときに生まれます。口にフォークがなければ、決定したときに生まれます。
    /// </para>
    /// <para>
    /// 生まれる食べ物は、<c>Foods</c> の一覧から選びます。
    /// 生む位置と向きは <c>Spawn Point</c> です。
    /// どの食べ物がいつ生まれるかは、各 Prefab の <see cref="FoodItem"/> が持っています。
    /// 生んだあとの動きは、食べ物に付ける <see cref="FoodFlight"/> が決めます。
    /// 体験者の前のフィールドは、<see cref="Standing.Field"/> から読みます。
    /// </para>
    /// <para>
    /// 体験者は顔を向けて狙い、欲しがっている人のところへ飛ばします。
    /// どこに届いたかは、落ちた所の DeliveryZone（Village）が決めます。
    /// </para>
    /// <para>
    /// 欲しい物と違う食べ物が届いたときの反応は、ここでは扱いません。
    /// <see cref="IFieldRequests.Received"/> を受ける側が足します。
    /// </para>
    /// </remarks>
    public sealed class FoodSpawner : MonoBehaviour, IFoodSpawner
    {
        [Tooltip("食べ物が生まれる位置と向き。空なら、親のリグの口（Mouth）。リグの外なら、このオブジェクトの位置と向き")]
        [SerializeField] Transform spawnPoint;

        [Tooltip("生んだ食べ物を、この子として置く（Hierarchy が散らからない・まとめて消せる）。位置と向きは Spawn Point のまま。空なら、シーンの直下。動く物や、拡大縮小した物（ミニチュアの台など）の子にすると、飛んでいる食べ物も一緒に動き・大きさが変わるので、動かない・倍率 1 の空の GameObject を入れる")]
        [SerializeField] Transform foodParent;

        [Tooltip("口から出て飛んでいく動きの設定（Assets/Data/FoodLaunchSettings）。速さ・見せる秒数・重力はそこで直す。空なら、警告を出して既定の値を使う")]
        [SerializeField] FoodLaunchSettings launchSettings;

        [Tooltip("生める食べ物の一覧（Assets/Prefabs/Food の Prefab）。食べ物を足したら、ここにも足す。生まれる条件は、各食べ物の FoodItem が持つ")]
        [SerializeField] FoodItem[] foods = new FoodItem[0];

        // Override で決めた、場面の間だけの対応です。一覧より先に使います。
        readonly Dictionary<TextureId, FoodItem> _overrides = new Dictionary<TextureId, FoodItem>();

        // 警告と例外の出し先です。テストで差し替えられるようにしています。
        internal static Action<string> ReportWarning = Debug.LogWarning;
        internal static Action<Exception> ReportException = Debug.LogException;

        IDevice _device;
        IFork _fork;
        TextureId _heldTexture;
        float _heldAt;

        /// <summary>生んだ食べ物を置く親です。<see langword="null"/> ならシーンの直下に置きます。</summary>
        public Transform FoodParent
        {
            get => foodParent;
            set => foodParent = value;
        }

        /// <summary>動きの設定です。Awake のあとは <see langword="null"/> になりません。</summary>
        internal FoodLaunchSettings LaunchSettings => launchSettings;

        /// <summary>食べ物を口から生む位置と向きです。</summary>
        internal Transform Mouth => Origin();

        /// <inheritdoc/>
        public event Action<Spawned> Spawned;

        /// <summary>
        /// 食べ物が口から出始めたときに出ます。<see cref="Spawned"/> の直前です。
        /// </summary>
        /// <remarks>Rigidbody がないか、Is Kinematic の食べ物は飛ばないので、出ません。</remarks>
        internal event Action<FoodFlight> FlightStarted;

        /// <summary>決定したあと、フォークを口から抜くのを待っている間 <see langword="true"/> です。</summary>
        public bool IsHolding { get; private set; }

        /// <summary><see cref="IsHolding"/> が変わったときに、変えたあとの値を運んで出ます。</summary>
        internal event Action<bool> HoldingChanged;

        /// <summary>抜くのを待っている食べ物を、生まずに取り消します。待っていなければ何もしません。</summary>
        /// <remarks>場面が替わるときに呼びます。前の場面で決めた食べ物を、次の場面に持ち込まないためです。</remarks>
        public void DropHeld() => SetHolding(false);

        /// <inheritdoc/>
        /// <remarks>
        /// チュートリアルで、噛んでいる間に生まれる物の影を見せるときに使います。
        /// <see cref="Override"/> で決めた対応があれば、それを返します。
        /// </remarks>
        public GameObject Preview(TextureId texture) => Resolve(Standing.Field, texture);

        /// <summary>
        /// 食感から食べ物を引いて、1 つ生みます。
        /// </summary>
        /// <param name="texture">決定したときの食感です。</param>
        /// <returns>
        /// 生んだ食べ物です。
        /// 食感が空なら、噛む前の決定なので何もせず <see langword="null"/> を返します。
        /// 合う食べ物が無ければ、警告を出して <see langword="null"/> を返します。
        /// </returns>
        /// <remarks>
        /// 生んだあと、<see cref="Spawned"/> を出します。
        /// </remarks>
        public GameObject Spawn(TextureId texture)
        {
            if (texture.IsEmpty) return null;

            FieldId field = Standing.Field;
            GameObject prefab = Resolve(field, texture);
            if (prefab == null)
            {
                ReportWarning("[FoodSpawner] 食感「" + texture + "」に対応する食べ物がありません（フィールド: "
                              + (field.IsEmpty ? "なし" : field.Value) + "）。");
                return null;
            }

            Debug.Log("[FoodSpawner] " + (field.IsEmpty ? "フィールドなし" : field.Value) + " / " + texture + " → " + prefab.name);

            Transform origin = Origin();
            GameObject instance = Instantiate(prefab, origin.position, origin.rotation, foodParent);
            instance.name = prefab.name;
            if (instance.TryGetComponent(out FoodItem item)) item.SetSource(prefab);

            Launch(instance, origin);
            RaiseSpawned(new Spawned(prefab, instance.transform.position));
            return instance;
        }

        /// <summary>
        /// この場面の間だけ、その食感ではフィールドによらず指定の食べ物を生むようにします。
        /// </summary>
        /// <param name="texture">対応を決め直す食感です。</param>
        /// <param name="food">
        /// 生ませる食べ物の Prefab です。<see cref="FoodItem"/> が付いている必要があります。
        /// <see langword="null"/> か、<see cref="FoodItem"/> が無ければ何もしません。
        /// </param>
        /// <remarks>
        /// チュートリアルが、生ませたい物を決めるときに使います。
        /// 場面が終わったら、<see cref="ClearOverrides"/> で戻します。
        /// </remarks>
        public void Override(TextureId texture, GameObject food)
        {
            if (food != null && food.TryGetComponent(out FoodItem item)) _overrides[texture] = item;
        }

        /// <summary><see cref="Override"/> で決めた対応を、すべて戻します。</summary>
        public void ClearOverrides() => _overrides.Clear();

        /// <summary>
        /// フィールドと食感に合う食べ物を選びます。
        /// </summary>
        /// <param name="field">体験者の前のフィールドです。空でもかまいません。</param>
        /// <param name="texture">食感です。空なら <see langword="null"/> を返します。</param>
        /// <returns>
        /// 合う食べ物の Prefab です。合う物が無ければ <see langword="null"/> です。
        /// </returns>
        /// <remarks>
        /// 場面の間だけの対応があれば、それを先に使います。
        /// 次に、フィールドが合う物を選びます。
        /// それも無ければ、フィールドが空で、どこでも生まれる物を選びます。
        /// </remarks>
        GameObject Resolve(FieldId field, TextureId texture)
        {
            if (texture.IsEmpty) return null;
            if (_overrides.TryGetValue(texture, out FoodItem chosen)) return chosen.gameObject;
            foreach (FoodItem item in foods)
                if (item != null && item.IsBornFrom(field, texture, anyField: false)) return item.gameObject;
            foreach (FoodItem item in foods)
                if (item != null && item.IsBornFrom(field, texture, anyField: true)) return item.gameObject;
            return null;
        }

        void Launch(GameObject instance, Transform origin)
        {
            if (!instance.TryGetComponent(out Rigidbody body) || body.isKinematic) return;
            FoodFlight flight = instance.AddComponent<FoodFlight>();
            flight.ShowThenLaunch(launchSettings, origin);
            FlightStarted?.Invoke(flight);
        }

        Transform Origin()
        {
            if (spawnPoint != null) return spawnPoint;
            PlayerRig rig = PlayerRig.Of(this);
            return rig != null && rig.Mouth != null ? rig.Mouth : transform;
        }

        void RaiseSpawned(Spawned spawned)
        {
            Action<Spawned> handlers = Spawned;
            if (handlers == null) return;
            // 1 つの購読先が例外を投げても、残りには届けます。例外は Console に出します。
            foreach (Action<Spawned> handler in handlers.GetInvocationList())
            {
                try { handler(spawned); }
                catch (Exception e) { ReportException(e); }
            }
        }

        void OnConfirmed(TextureId texture)
        {
            // 抜くのを待つ間に、もう一度押しても、決めた食感は変えません。
            if (IsHolding) return;
            // 生まれる物がないときは待たせず、Spawn に警告を出させます。
            if (!launchSettings.WaitsForPullOut || _fork == null || !_fork.InMouth || Preview(texture) == null)
            {
                Spawn(texture);
                return;
            }
            _heldTexture = texture;
            _heldAt = Time.time;
            SetHolding(true);
        }

        void Fork_MouthLeft() => ReleaseHeld();

        void Update()
        {
            if (IsHolding && Time.time - _heldAt >= launchSettings.MaxHoldSeconds) ReleaseHeld();
        }

        // どこへ飛ぶかは、決定したときではなく、抜いたときの顔の向きで決まります。
        void ReleaseHeld()
        {
            if (!IsHolding) return;
            SetHolding(false);
            Spawn(_heldTexture);
        }

        void SetHolding(bool holding)
        {
            if (IsHolding == holding) return;
            IsHolding = holding;
            HoldingChanged?.Invoke(holding);
        }

        void Awake()
        {
            if (foods.Length == 0) Debug.LogError("[FoodSpawner] 生める食べ物の一覧（Foods）が空です。", this);
            if (launchSettings != null) return;
            Debug.LogWarning("[FoodSpawner] 動きの設定（Launch Settings）が空なので、既定の値を使います。", this);
            launchSettings = ScriptableObject.CreateInstance<FoodLaunchSettings>();
        }

        void OnEnable()
        {
            PlayerRig rig = PlayerRig.Of(this);
            _device = rig != null ? rig.Device : null;
            if (_device == null)
            {
                Debug.LogError("[FoodSpawner] 親のリグ（PlayerRig）にデバイスがないので、食べ物を生めません。", this);
                return;
            }
            _device.Confirmed += OnConfirmed;
            _fork = rig.Fork;
            if (_fork != null) _fork.MouthLeft += Fork_MouthLeft;
        }

        void OnDisable()
        {
            if (_device != null) _device.Confirmed -= OnConfirmed;
            _device = null;
            if (_fork != null) _fork.MouthLeft -= Fork_MouthLeft;
            _fork = null;
            DropHeld();
        }
    }
}
