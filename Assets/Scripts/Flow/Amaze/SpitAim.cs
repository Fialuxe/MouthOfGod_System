using MouthOfGod.Food;
using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// 口から出た食べ物が狙った所に落ちるように、口の向きを求めます。
    /// </summary>
    /// <remarks>
    /// <see cref="FoodFlight"/> と同じ加速と落ち方で計算します。
    /// 食べ物の飛び方を変えたら、ここも合わせます。
    /// </remarks>
    public static class SpitAim
    {
        private const float LowestPitchDegrees = -85f;
        private const float HighestPitchDegrees = 40f;
        private const int SearchSteps = 24;
        private const int MaxSimulatedSteps = 400;

        /// <summary>口から目標へ飛ばすときの、口の向きを返します。</summary>
        /// <param name="mouth">食べ物が出る位置です。ワールド座標です。</param>
        /// <param name="target">落としたい位置です。ワールド座標です。</param>
        /// <param name="settings">食べ物の飛ばし方です。null は渡せません。</param>
        /// <returns>+z が飛ばす方向になる回転です。</returns>
        public static Quaternion GetFacingToHit(Vector3 mouth, Vector3 target, FoodLaunchSettings settings)
        {
            Vector3 flat = target - mouth;
            flat.y = 0f;
            Quaternion yaw = Quaternion.LookRotation(flat.sqrMagnitude > 1e-6f ? flat : Vector3.forward);

            // 低い弾道では、上を向くほど遠くへ届くので、二分探索で求まります。
            float low = LowestPitchDegrees;
            float high = HighestPitchDegrees;
            for (int i = 0; i < SearchSteps; i++)
            {
                float middle = (low + high) * 0.5f;
                if (GetHeightAtDistance(middle, flat.magnitude, settings) > target.y - mouth.y)
                {
                    high = middle;
                }
                else
                {
                    low = middle;
                }
            }

            return yaw * Quaternion.Euler(-(low + high) * 0.5f, 0f, 0f);
        }

        private static float GetHeightAtDistance(float pitchDegrees, float distance, FoodLaunchSettings settings)
        {
            float step = Time.fixedDeltaTime;
            Vector2 facing = GetDirection(pitchDegrees);
            Vector2 launch = GetDirection(pitchDegrees + settings.LiftDegrees);
            Vector2 position = facing * settings.ShowDistance;
            Vector2 velocity = Vector2.zero;
            float portion = 0f;
            for (int i = 0; i < MaxSimulatedSteps && position.x < distance; i++)
            {
                float next = Mathf.Min(1f, portion + step / settings.AccelerateSeconds);
                velocity += launch * (settings.LaunchSpeed * (next - portion));
                velocity.y += Physics.gravity.y * settings.GravityScale * next * step;
                position += velocity * step;
                portion = next;
            }

            return position.x < distance ? float.NegativeInfinity : position.y;
        }

        private static Vector2 GetDirection(float degrees)
        {
            return new Vector2(Mathf.Cos(degrees * Mathf.Deg2Rad), Mathf.Sin(degrees * Mathf.Deg2Rad));
        }
    }
}
