using System.Collections.Generic;
using UnityEngine;

namespace MouthOfGod.Village
{
    /// <summary>間違った食べ物を燃やす火です。食べ物だけを燃やし、自分で小さくなって消えます。</summary>
    /// <remarks>
    /// <para>
    /// 火はほかの物に燃え移りません。いくら間違えても、同時に燃えるのは <c>maxBurning</c> 個までです。
    /// 村が火の海にならないようにするためです。
    /// </para>
    /// <para>
    /// 上限を超えたら、いちばん古い火の新しい炎を止めます。
    /// 出ている炎・火の粉・煙は最後まで残るので、急に消えたようには見えません。
    /// </para>
    /// </remarks>
    [RequireComponent(typeof(ParticleSystem))]
    public sealed class WrongFoodFire : MonoBehaviour
    {
        [Tooltip("同時に燃えていてよい火の数です。村 1 つの火ではなく、すべてのフィールドの合計です。")]
        [SerializeField, Min(1)] int maxBurning = 3;

        static readonly List<WrongFoodFire> Burning = new List<WrongFoodFire>();

        void OnEnable()
        {
            Burning.Add(this);
            while (Burning.Count > maxBurning) Burning[0].DieDown();
        }

        void OnDisable() => Burning.Remove(this);

        void DieDown()
        {
            Burning.Remove(this);
            GetComponent<ParticleSystem>().Stop(withChildren: true, ParticleSystemStopBehavior.StopEmitting);
        }
    }
}
