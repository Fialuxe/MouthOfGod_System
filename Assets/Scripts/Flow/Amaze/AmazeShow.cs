using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// A MAZE. 版のシーンが始まったとき、遊ぶか、映像を撮るかを決めます。
    /// </summary>
    /// <remarks>
    /// 起動の引数に <c>-amazeFilm 出力フォルダ</c> があれば、場面を順に撮り、終わったら閉じます。
    /// <c>-amazeShots hook,title</c> で撮る場面を、<c>-amazeKeepEvery 15</c> で残すコマの間隔を選べます。
    /// 引数がなければ、ゲームを始めます。
    /// </remarks>
    public sealed class AmazeShow : MonoBehaviour
    {
        private const int WarmUpFrames = 3;

        // 場面ごとにシーンを読み直すので、残りの場面はシーンの外に持ちます。
        private static Queue<string> _remainingShots;

        [SerializeField]
        private AmazeStage _stage;

        [SerializeField]
        private AmazeFilm _film;

        [SerializeField]
        private FilmRecorder _recorder;

        [SerializeField]
        private AmazeGame _game;

        [SerializeField]
        [Tooltip("映像を書き出す ffmpeg の場所です。")]
        private string _ffmpegPath = "/opt/homebrew/bin/ffmpeg";

        private IEnumerator Start()
        {
            string outputFolder = FindArgument("-amazeFilm");
            if (outputFolder == null)
            {
                _game.enabled = true;
                yield break;
            }

            if (_remainingShots == null)
            {
                string chosen = FindArgument("-amazeShots");
                _remainingShots = new Queue<string>(chosen == null ? AmazeFilm.ShotNames : chosen.Split(','));
                Directory.CreateDirectory(outputFolder);
            }

            yield return RecordNextShot(outputFolder);
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ForgetRemainingShots()
        {
            _remainingShots = null;
        }

        private IEnumerator RecordNextShot(string outputFolder)
        {
            string shot = _remainingShots.Dequeue();
            Time.captureFramerate = 30;
            KeepAnimatingOffscreen();
            for (int i = 0; i < WarmUpFrames; i++)
            {
                yield return null;
            }

            int keepEvery = int.TryParse(FindArgument("-amazeKeepEvery"), out int parsed) ? parsed : 1;
            float startedAt = Time.realtimeSinceStartup;
            _recorder.StartRecording(_stage.Camera, _ffmpegPath, Path.Combine(outputFolder, shot + ".mp4"), keepEvery);
            yield return _film.PlayShot(shot);
            _recorder.FinishRecording();
            Debug.Log($"[Amaze] {shot}: {Time.realtimeSinceStartup - startedAt:F1} 秒で撮りました。");

            if (_remainingShots.Count > 0)
            {
                SceneManager.LoadScene(SceneManager.GetActiveScene().name);
                yield break;
            }

            QuitWithSuccess();
        }

        // 録画では画面に何も出さないので、Unity は「見えていない」と判断して村人の動きを止めます。
        private static void KeepAnimatingOffscreen()
        {
            foreach (Animator animator in FindObjectsByType<Animator>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            }
        }

        private static void QuitWithSuccess()
        {
#if UNITY_EDITOR
            // Play 中に Unity を閉じると落ちます。Play を終えたあとの片付けは、AmazeFilmExport がします。
            UnityEditor.EditorApplication.ExitPlaymode();
#else
            Application.Quit();
#endif
        }

        private static string FindArgument(string argumentName)
        {
            string[] arguments = Environment.GetCommandLineArgs();
            int index = Array.IndexOf(arguments, argumentName);
            return index >= 0 && index + 1 < arguments.Length ? arguments[index + 1] : null;
        }
    }
}
