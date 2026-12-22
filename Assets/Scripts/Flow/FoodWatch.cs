using System;
using System.Collections.Generic;
using MouthOfGod.Core;
using MouthOfGod.Food;
using UnityEngine;
using DeliveredFood = MouthOfGod.Core.Delivered;
using SpawnedFood = MouthOfGod.Core.Spawned;

namespace MouthOfGod.Flow
{
    /// <summary>生まれた食べ物と、届いた食べ物を、場面の間ずっと覚えておきます。</summary>
    /// <remarks>
    /// <para>
    /// <see cref="Player.Spawned"/> は、呼んだ後の 1 つだけを受け取ります。
    /// 巫女が話している間に生まれた物も見落とさないために、こちらを使います。
    /// </para>
    /// <para>
    /// 作ったときにシーンにあるフィールドだけを見ます。
    /// 使い終わったら <see cref="Dispose"/> を呼びます。<c>using</c> で作ると、場面が飛ばされても呼ばれます。
    /// </para>
    /// </remarks>
    public sealed class FoodWatch : IDisposable
    {
        readonly Queue<(GameObject Food, string Field, FoodFlight Flight)> _born = new Queue<(GameObject, string, FoodFlight)>();
        readonly List<Delivery> _deliveries = new List<Delivery>();
        int _takenDeliveries;
        FoodFlight _lastFlight;
        readonly List<IFieldRequests> _fields = new List<IFieldRequests>();
        readonly IFoodSpawner _spawner;

        public FoodWatch()
        {
            _spawner = PlayerRig.Current != null ? PlayerRig.Current.FoodSpawner : null;
            if (_spawner is FoodSpawner flights) flights.FlightStarted += Spawner_FlightStarted;
            if (_spawner != null) _spawner.Spawned += Spawner_Spawned;
            else Debug.LogWarning("[Flow.FoodWatch] リグに食べ物を生む所がないので、生まれた食べ物を受け取れません。");

            _fields.AddRange(Fields.All);
            foreach (IFieldRequests field in _fields) field.Received += Field_Received;
        }

        /// <summary>まだ <see cref="TakeFood"/> で受け取っていない食べ物があるとき <see langword="true"/> です。</summary>
        public bool HasFood => _born.Count > 0;

        /// <summary>生まれた食べ物を、古い順に 1 つ受け取ります。</summary>
        /// <returns>食べ物の元の Prefab です。無ければ <see langword="null"/> です。</returns>
        /// <remarks>生まれたときに立っていた場所は、<see cref="TakenFrom"/> に入ります。</remarks>
        public GameObject TakeFood()
        {
            if (_born.Count == 0) return null;
            (GameObject food, string field, FoodFlight flight) = _born.Dequeue();
            TakenFrom = field;
            TakenFlight = flight;
            return food;
        }

        /// <summary>最後に <see cref="TakeFood"/> で受け取った食べ物が生まれたときに、立っていた場所です。どこでもなければ空文字です。</summary>
        public string TakenFrom { get; private set; } = "";

        /// <summary>最後に <see cref="TakeFood"/> で受け取った食べ物の動きです。飛ばない食べ物なら <see langword="null"/> です。</summary>
        public FoodFlight TakenFlight { get; private set; }

        /// <summary>まだ <see cref="TakeDelivery"/> で受け取っていない届け物があるとき <see langword="true"/> です。</summary>
        public bool HasDelivery => _takenDeliveries < _deliveries.Count;

        /// <summary>届いた食べ物を、古い順に 1 つ受け取ります。</summary>
        /// <returns>届いた食べ物です。無ければ <see langword="null"/> です。</returns>
        public Delivery? TakeDelivery() => HasDelivery ? _deliveries[_takenDeliveries++] : null;

        /// <summary>指定した食べ物が、指定したフィールドに一度でも届いたかを返します。</summary>
        /// <param name="field">フィールドの ID です。</param>
        /// <param name="food">食べ物の元の Prefab です。</param>
        public bool HasDelivered(string field, GameObject food)
        {
            foreach (Delivery delivery in _deliveries)
                if (delivery.Field == field && delivery.Food == food) return true;
            return false;
        }

        /// <summary>食べ物の受け取りをやめます。</summary>
        public void Dispose()
        {
            if (_spawner is FoodSpawner flights) flights.FlightStarted -= Spawner_FlightStarted;
            if (_spawner != null) _spawner.Spawned -= Spawner_Spawned;
            foreach (IFieldRequests field in _fields) field.Received -= Field_Received;
            _fields.Clear();
        }

        // Spawned の直前に出ます。飛ばない食べ物では出ないので、受け取ったら空に戻します。
        void Spawner_FlightStarted(FoodFlight flight) => _lastFlight = flight;

        void Spawner_Spawned(SpawnedFood spawned)
        {
            _born.Enqueue((spawned.Food, Player.Field, _lastFlight));
            _lastFlight = null;
        }

        void Field_Received(DeliveredFood delivered)
        {
            Debug.Log($"[Flow] 届きました: {delivered.Field} に {(delivered.Food != null ? delivered.Food.name : "?")}（{delivered.Kind}）");
            _deliveries.Add(new Delivery(delivered.Field.ToString(), delivered.Food, delivered.WasRequested));
        }
    }
}
