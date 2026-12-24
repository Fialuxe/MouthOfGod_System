using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// カメラの絵を 1 コマずつ ffmpeg へ渡し、動画にします。
    /// </summary>
    /// <remarks>
    /// ゲームの時間をコマ数で進めるので、描画が遅くても動画の速さは変わりません。
    /// 合図（噛んだ、落ちた、割れた）の時刻も書き出し、音を絵に合わせられるようにします。
    /// </remarks>
    [DefaultExecutionOrder(32000)] // その場面の動きが、すべて決まったあとに撮ります。
    public sealed class FilmRecorder : MonoBehaviour
    {
        private const int Width = 1920;
        private const int Height = 1080;
        private const int FramesPerSecond = 30;
        private const int Samples = 4;

        private readonly StringBuilder _cues = new StringBuilder();
        private Camera _camera;
        private RenderTexture _target;
        private Texture2D _readback;
        private Process _encoder;
        private string _cuePath;
        private int _frame;
        private int _keepEvery = 1;
        private int _projectSamples;

        /// <summary>撮っている間は <see langword="true"/> です。</summary>
        public bool IsRecording => _encoder != null;

        private void LateUpdate()
        {
            if (!IsRecording)
            {
                return;
            }

            // 何コマかに 1 度だけ残すと、動きを確かめる試し撮りが速く終わります。
            if (_frame % _keepEvery == 0)
            {
                _camera.Render();
                RenderTexture.active = _target;
                _readback.ReadPixels(new Rect(0, 0, Width, Height), 0, 0, recalculateMipMaps: false);
                RenderTexture.active = null;
                byte[] pixels = _readback.GetRawTextureData();
                _encoder.StandardInput.BaseStream.Write(pixels, 0, pixels.Length);
            }

            _frame++;
        }

        private void OnDestroy()
        {
            FinishRecording();
        }

        /// <summary>撮り始めます。</summary>
        /// <param name="camera">撮るカメラです。null は渡せません。</param>
        /// <param name="ffmpegPath">ffmpeg の場所です。</param>
        /// <param name="outputPath">動画の書き出し先です。同じ名前の .csv に、合図の時刻を書きます。</param>
        /// <param name="keepEvery">何コマに 1 度残すかです。1 なら、すべて残します。</param>
        public void StartRecording(Camera camera, string ffmpegPath, string outputPath, int keepEvery)
        {
            Time.captureFramerate = FramesPerSecond;
            _camera = camera;
            _keepEvery = Mathf.Max(1, keepEvery);
            _frame = 0;
            _cues.Clear();

            // 描画先とプロジェクトの設定で数が違うと、毎コマのエラーになります。撮り終えたら戻します。
            _projectSamples = UniversalRenderPipeline.asset.msaaSampleCount;
            UniversalRenderPipeline.asset.msaaSampleCount = Samples;
            _cuePath = Path.ChangeExtension(outputPath, ".csv");
            _target = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB)
            {
                antiAliasing = Samples,
            };
            _readback = new Texture2D(Width, Height, TextureFormat.RGBA32, mipChain: false);
            _camera.targetTexture = _target;
            _encoder = Process.Start(new ProcessStartInfo
            {
                FileName = ffmpegPath,
                Arguments = $"-loglevel error -y -f rawvideo -pix_fmt rgba -s {Width}x{Height} "
                            + $"-r {FramesPerSecond / (float)_keepEvery} -i - -vf vflip "
                            + $"-c:v libx264 -preset veryfast -crf 12 -pix_fmt yuv420p \"{outputPath}\"",
                RedirectStandardInput = true,
                UseShellExecute = false,
            });
        }

        /// <summary>いまの時刻に、音の合図を書きます。撮っていなければ何もしません。</summary>
        /// <param name="cueName">合図の名前です。</param>
        public void MarkCue(string cueName)
        {
            if (IsRecording)
            {
                _cues.AppendLine(FormattableString.Invariant($"{_frame / (float)FramesPerSecond:F3},{cueName}"));
            }
        }

        /// <summary>撮り終え、動画と合図のファイルを閉じます。</summary>
        public void FinishRecording()
        {
            if (!IsRecording)
            {
                return;
            }

            _encoder.StandardInput.Close();
            _encoder.WaitForExit();
            _encoder.Dispose();
            _encoder = null;
            File.WriteAllText(_cuePath, _cues.ToString());
            UniversalRenderPipeline.asset.msaaSampleCount = _projectSamples;
            _camera.targetTexture = null;
            _target.Release();
            Destroy(_target);
            Destroy(_readback);
        }
    }
}
