using UnityEngine.XR;

namespace MouthOfGod.Flow
{
    /// <summary>ヘッドセットが頭にあるかを調べる入口です。</summary>
    public static class Headset
    {
        /// <summary>頭にあれば <see langword="true"/>、外していれば <see langword="false"/> です。</summary>
        /// <value>ヘッドセットがないか、かぶったことを調べられない機種なら <see langword="null"/> です。</value>
        public static bool? IsWorn
        {
            get
            {
                InputDevice headset = InputDevices.GetDeviceAtXRNode(XRNode.Head);
                return headset.isValid && headset.TryGetFeatureValue(CommonUsages.userPresence, out bool isWorn) ? isWorn : null;
            }
        }
    }
}
