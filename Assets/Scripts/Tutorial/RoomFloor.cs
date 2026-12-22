using MouthOfGod.Core;
using UnityEngine;

namespace MouthOfGod.Tutorial
{
    /// <summary>
    /// 部屋の床を、体験者が実際に立っている床の高さに合わせます。
    /// </summary>
    /// <remarks>
    /// AprilTag で合わせると、フィールドではなく体験者のリグが動きます。
    /// タグは机の上にあるので、床はリグの原点の高さまで下がります。台の脚は、その下まで届く長さです。
    /// タグを使わないときは、リグの原点が 0 なので、床も 0 のままです。
    /// </remarks>
    public sealed class RoomFloor : MonoBehaviour
    {
        [Tooltip("床の高さに足す値です。単位はメートルです。撮影で台を高く見せたいときは、マイナスにします。")]
        [SerializeField] float offsetMeters;

        [Tooltip("床を下げる限界です。台の脚が届く深さより浅くします。単位はメートルです。")]
        [SerializeField] float lowestMeters = -1.25f;

        void LateUpdate()
        {
            PlayerRig rig = PlayerRig.Current;
            float floor = rig != null ? rig.transform.position.y : 0f;
            float y = Mathf.Clamp(floor + offsetMeters, lowestMeters, 0f);
            if (!Mathf.Approximately(transform.position.y, y))
                transform.position = new Vector3(transform.position.x, y, transform.position.z);
        }
    }
}
