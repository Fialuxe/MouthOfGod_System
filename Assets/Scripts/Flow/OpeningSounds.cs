using UnityEngine;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// 始まりの合図の音です。拍子木と、大太鼓です。
    /// </summary>
    /// <remarks>
    /// 音はコードで作るので、音声ファイルは要りません。
    /// 作った音は残るので、使い終わったら <see cref="DestroyClipsAfterPlaying"/> を呼びます。
    /// </remarks>
    public sealed class OpeningSounds
    {
        private const int SampleRate = 44100;
        private const float ClapSeconds = 0.4f;
        private const float DrumSeconds = 1.4f;

        private readonly AudioClip _clap = CreateClap();
        private readonly AudioClip _drum = CreateDrum();

        /// <summary>拍子木を 1 回鳴らします。</summary>
        /// <param name="volume">音の大きさ（0〜1）です。0 なら鳴らしません。</param>
        public void PlayClap(float volume) => PlayNearHead(_clap, volume);

        /// <summary>始まりの太鼓を 1 回鳴らします。</summary>
        /// <param name="volume">音の大きさ（0〜1）です。0 なら鳴らしません。</param>
        public void PlayDrum(float volume) => PlayNearHead(_drum, volume);

        /// <summary>鳴っている音が終わるのを待って、作った音を消します。</summary>
        /// <remarks>呼んだあとは、このインスタンスで音を鳴らしません。</remarks>
        public void DestroyClipsAfterPlaying()
        {
            Object.Destroy(_clap, ClapSeconds * 2f);
            Object.Destroy(_drum, DrumSeconds * 2f);
        }

        // 立つ位置で聞こえ方が変わらないよう、頭の所で鳴らします。
        private static void PlayNearHead(AudioClip clip, float volume)
        {
            if (volume <= 0f)
            {
                return;
            }

            Camera viewer = Camera.main;
            AudioSource.PlayClipAtPoint(clip, viewer != null ? viewer.transform.position : Vector3.zero, volume);
        }

        // 堅い木を打ち合わせた、高く短い音です。倍音を整数倍からずらすと、金属ではなく木に聞こえます。
        private static AudioClip CreateClap()
        {
            var samples = new float[Mathf.CeilToInt(SampleRate * ClapSeconds)];
            for (int i = 0; i < samples.Length; i++)
            {
                float seconds = i / (float)SampleRate;
                float turn = 2f * Mathf.PI * seconds;
                float attack = Mathf.Clamp01(seconds / 0.0006f);
                float low = Mathf.Sin(turn * 1240f) * Mathf.Exp(-seconds * 34f);
                float middle = 0.6f * Mathf.Sin(turn * 2870f) * Mathf.Exp(-seconds * 55f);
                float high = 0.35f * Mathf.Sin(turn * 4630f) * Mathf.Exp(-seconds * 110f);
                samples[i] = 0.5f * attack * (low + middle + high);
            }

            return CreateClip("OpeningClap", samples);
        }

        // 低く長く響く音です。打った直後だけ高くして、皮を叩いた感じを出します。
        private static AudioClip CreateDrum()
        {
            var samples = new float[Mathf.CeilToInt(SampleRate * DrumSeconds)];
            float phase = 0f;
            for (int i = 0; i < samples.Length; i++)
            {
                float seconds = i / (float)SampleRate;
                phase += 2f * Mathf.PI * Mathf.Lerp(78f, 150f, Mathf.Exp(-seconds * 30f)) / SampleRate;
                float attack = Mathf.Clamp01(seconds / 0.002f);
                float body = Mathf.Sin(phase) * Mathf.Exp(-seconds * 3.6f);
                float skin = 0.45f * Mathf.Sin(2.1f * phase) * Mathf.Exp(-seconds * 9f);
                float hit = 0.3f * Mathf.Sin(6.3f * phase) * Mathf.Exp(-seconds * 40f);
                samples[i] = 0.6f * attack * (body + skin + hit);
            }

            return CreateClip("OpeningDrum", samples);
        }

        private static AudioClip CreateClip(string clipName, float[] samples)
        {
            AudioClip clip = AudioClip.Create(clipName, samples.Length, 1, SampleRate, false);
            clip.SetData(samples, 0);
            return clip;
        }
    }
}
