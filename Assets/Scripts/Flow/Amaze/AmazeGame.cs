using System.Collections;
using System.Collections.Generic;
using MouthOfGod.Amaze;
using MouthOfGod.Core;
using MouthOfGod.Village;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

namespace MouthOfGod.Flow
{
    /// <summary>
    /// フォークも Quest もない審査員が、自宅のパソコンで遊べる版です。
    /// </summary>
    /// <remarks>
    /// <para>
    /// 噛んでいる間は口が閉じ、画面が暗くなります。見えるのは舌の上の袋だけです。
    /// 口の中の感覚で選ぶ、という本編の遊びを、暗さと音と振動に置き換えています。
    /// </para>
    /// <para>
    /// 食べ物の生まれ方、届いたときの反応、絵馬の割れ方は、どれも本編の部品をそのまま使います。
    /// </para>
    /// </remarks>
    public sealed class AmazeGame : MonoBehaviour
    {
        private const float MoveSeconds = 0.45f;
        private const float BiteSeconds = 0.09f;
        private const float OpenSeconds = 0.22f;
        private const float DarkLight = 0.3f;
        private const float ResultLockSeconds = 1.5f;

        // 台のまわりを時計回りに歩く順です。
        private static readonly string[] FieldOrder = { "village", "mountain", "grassland", "sea" };

        private static readonly string[] TextureNames = { "ROCK HARD", "FIRM", "SPRINGY", "SOFT", "MUSHY", "LIMP" };

        private static readonly Color Milk = new Color(1f, 0.97f, 0.9f);
        private static readonly Color Yolk = new Color(1f, 0.83f, 0.1f);
        private static readonly Color Gum = new Color(1f, 0.36f, 0.45f);
        private static readonly Color Sky = new Color(0.45f, 0.83f, 0.95f);

        [SerializeField]
        private AmazeStage _stage;

        [SerializeField]
        private AudioSource _audio;

        [SerializeField]
        [Tooltip("食感の音です。固い方から並べます。MouthDevice の Textures と同じ数にします。")]
        private AudioClip[] _textureSounds = new AudioClip[0];

        [SerializeField]
        private AudioClip _biteSound;

        [SerializeField]
        private AudioClip _spitSound;

        [SerializeField]
        [Tooltip("遊ぶ時間です。単位は秒です。")]
        [Min(10f)]
        private float _playSeconds = 120f;

        private readonly List<IFieldRequests> _listenedFields = new List<IFieldRequests>();
        private int _fieldIndex;
        private int _fedCount;
        private int _brokenCount;
        private float _angleDegrees;

        private static bool IsBiteHeld =>
            (Keyboard.current != null && Keyboard.current.spaceKey.isPressed)
            || (Gamepad.current != null && Gamepad.current.buttonSouth.isPressed);

        private static bool WasBitePressed =>
            (Keyboard.current != null && Keyboard.current.spaceKey.wasPressedThisFrame)
            || (Gamepad.current != null && Gamepad.current.buttonSouth.wasPressedThisFrame);

        private string CurrentField => FieldOrder[_fieldIndex];

        private void OnEnable()
        {
            _stage.Device.TextureChanged += Device_TextureChanged;
            StartCoroutine(PlayFromTitleToResult());
        }

        private void OnDisable()
        {
            _stage.Device.TextureChanged -= Device_TextureChanged;
            foreach (IFieldRequests field in _listenedFields)
            {
                field.Received -= Field_Received;
            }

            _listenedFields.Clear();
            Gamepad.current?.ResetHaptics();
        }

        private IEnumerator PlayFromTitleToResult()
        {
            yield return ShowTitleUntilPressed();
            ListenToFields();
            foreach (string field in FieldOrder)
            {
                OpenNextWish(field);
            }

            _stage.PaintBackdrop(Sky, Milk);
            _angleDegrees = GetFieldAngle(_fieldIndex);
            LookFromCurrentAngle();
            yield return MoveJaw(1f, OpenSeconds);
            float endsAt = Time.time + _playSeconds;
            ShowWish();
            while (Time.time < endsAt && HasAnyWish())
            {
                int step = ReadWalkStep();
                if (step != 0)
                {
                    yield return WalkToField((_fieldIndex + step + FieldOrder.Length) % FieldOrder.Length);
                }
                else if (WasBitePressed)
                {
                    yield return BiteFeelAndSpit();
                }

                ShowRemainingTime(endsAt - Time.time);
                yield return null;
            }

            yield return ShowResultUntilPressed();
        }

        private IEnumerator ShowTitleUntilPressed()
        {
            _stage.Fork.gameObject.SetActive(false);
            _stage.PaintBackdrop(Yolk, Gum);
            _stage.PlaceMouth(new Vector3(0f, 0.72f, -0.1f), new Vector3(0f, 0.72f, -3f), scale: 1.05f);
            _stage.LookFromOutside(new Vector3(0f, 0.8f, -2.5f), new Vector3(0f, 0.83f, 0f), 42f);
            PlaceTopAndBottomText();
            _stage.Headline.ShowMessage("MOUTH OF GOD", Milk);
            _stage.Caption.ShowMessage("PRESS SPACE TO BECOME GOD", Milk);
            while (!WasBitePressed)
            {
                _stage.Mouth.Open = 0.35f + 0.25f * Mathf.Sin(Time.time * 1.6f);
                yield return null;
            }

            yield return CloseJawWithBite();
        }

        private IEnumerator BiteFeelAndSpit()
        {
            yield return CloseJawWithBite();
            _stage.Headline.ClearMessage();
            _stage.Caption.ShowMessage("HOLD. FEEL. LET GO WHEN IT FEELS RIGHT.", Milk);
            Standing.Set(new FieldId(CurrentField));
            ForkProp fork = _stage.Fork;
            fork.gameObject.SetActive(true);
            fork.HasCloud = false;
            _stage.Mouth.InnerLight = DarkLight;
            _stage.Device.StartBiting();
            while (IsBiteHeld)
            {
                fork.Fullness = _stage.Device.Fullness;
                Transform mouth = _stage.Mouth.transform;
                fork.transform.SetPositionAndRotation(
                    mouth.TransformPoint(new Vector3(0f, -0.1f, -0.12f)), mouth.rotation * Quaternion.Euler(8f, 180f, 0f));
                yield return null;
            }

            Gamepad.current?.ResetHaptics();
            fork.gameObject.SetActive(false);
            _stage.Mouth.InnerLight = 0f;
            _stage.Mouth.Open = 0.6f;
            _stage.AimSpitAt(FindSpitTarget());
            GameObject born = _stage.PreviewFood(_stage.Device.Current);
            _stage.Device.ConfirmAndRelease();
            _audio.PlayOneShot(_spitSound);
            yield return MoveJaw(1f, OpenSeconds);
            if (born != null)
            {
                string feel = TextureNames[_stage.Device.TextureIndex];
                _stage.Caption.ShowMessage($"{feel} = {born.name.ToUpperInvariant()}", Yolk);
            }
        }

        private IEnumerator WalkToField(int nextIndex)
        {
            float from = _angleDegrees;
            float turn = Mathf.DeltaAngle(from, GetFieldAngle(nextIndex));
            _stage.Headline.ClearMessage();
            for (float elapsed = 0f; elapsed < MoveSeconds; elapsed += Time.deltaTime)
            {
                _angleDegrees = from + turn * Mathf.SmoothStep(0f, 1f, elapsed / MoveSeconds);
                LookFromCurrentAngle();
                yield return null;
            }

            _fieldIndex = nextIndex;
            _angleDegrees = GetFieldAngle(nextIndex);
            LookFromCurrentAngle();
            ShowWish();
        }

        private IEnumerator ShowResultUntilPressed()
        {
            yield return CloseJawWithBite();
            _stage.PaintBackdrop(Gum, Yolk);
            _stage.PlaceMouth(new Vector3(0f, 0.7f, 0f), new Vector3(0f, 0.7f, -3f), scale: 0.9f);
            _stage.LookFromOutside(new Vector3(0f, 0.8f, -2.4f), new Vector3(0f, 0.72f, 0f), 42f);
            PlaceTopAndBottomText();
            _stage.Headline.ShowMessage($"FED {_fedCount}. BROKE {_brokenCount}.", Milk);
            _stage.Caption.ShowMessage("SPACE TO BE BORN AGAIN", Milk);

            // 時間切れの瞬間に噛もうとしていた人が、結果を読む前に始め直さないようにします。
            yield return new WaitForSeconds(ResultLockSeconds);
            while (!WasBitePressed)
            {
                _stage.Mouth.Open = 0.35f + 0.25f * Mathf.Sin(Time.time * 1.6f);
                yield return null;
            }

            SceneManager.LoadScene(SceneManager.GetActiveScene().name);
        }

        private IEnumerator CloseJawWithBite()
        {
            yield return MoveJaw(0f, BiteSeconds);
            _audio.PlayOneShot(_biteSound);
            _stage.ShakeView(1f);
        }

        private IEnumerator MoveJaw(float amount, float seconds)
        {
            float from = _stage.Mouth.Open;
            for (float elapsed = 0f; elapsed < seconds; elapsed += Time.deltaTime)
            {
                _stage.Mouth.Open = Mathf.Lerp(from, amount, Mathf.SmoothStep(0f, 1f, elapsed / seconds));
                yield return null;
            }

            _stage.Mouth.Open = amount;
        }

        private void ListenToFields()
        {
            foreach (IFieldRequests field in Fields.All)
            {
                field.Received += Field_Received;
                _listenedFields.Add(field);
            }
        }

        private void OpenNextWish(string field)
        {
            FieldStages stages = _stage.FindField(field);
            if (stages != null && !stages.IsOpen && stages.CanOpen)
            {
                stages.Open();
            }
        }

        private bool HasAnyWish()
        {
            foreach (IFieldRequests field in _listenedFields)
            {
                if (field.IsOpen || field.CanOpen)
                {
                    return true;
                }
            }

            return false;
        }

        private void ShowWish()
        {
            _stage.PlaceText(_stage.Headline, new Vector2(0.5f, 0.86f), new Vector2(0.72f, 0.14f));
            _stage.PlaceText(_stage.Caption, new Vector2(0.5f, 0.09f), new Vector2(0.9f, 0.085f));
            FieldStages stages = _stage.FindField(CurrentField);
            bool isAsking = stages.IsOpen && stages.Current != null;
            _stage.Headline.ShowMessage(
                isAsking ? $"WE PRAY FOR {stages.Current.name.ToUpperInvariant()}" : "NOBODY PRAYS HERE", isAsking ? Milk : Gum);
            _stage.Caption.ShowMessage("HOLD SPACE: BITE    ARROWS: WALK", Milk);
        }

        private void ShowRemainingTime(float seconds)
        {
            // 残り時間は、数字でなく空の色で伝えます。口の中に時計はないためです。
            float spent = 1f - Mathf.Clamp01(seconds / _playSeconds);
            _stage.PaintBackdrop(Color.Lerp(Sky, Gum, spent), Color.Lerp(Milk, Yolk, spent));
        }

        private Vector3 FindSpitTarget()
        {
            FieldStages stages = _stage.FindField(CurrentField);
            if (stages.IsOpen && stages.Current != null)
            {
                VillagerMood asker = _stage.FindVillagerWanting(stages, stages.Current);
                if (asker != null)
                {
                    return _stage.GetSpotOnlyFor(asker);
                }
            }

            return GetFieldDirection(_fieldIndex) * 0.4f + Vector3.up * 0.1f;
        }

        private void LookFromCurrentAngle()
        {
            Vector3 direction = Quaternion.Euler(0f, _angleDegrees, 0f) * Vector3.forward;
            _stage.LookFromInsideMouth(direction * 1.02f + Vector3.up * 0.6f, direction * 0.42f + Vector3.up * 0.1f);
        }

        private void PlaceTopAndBottomText()
        {
            _stage.PlaceText(_stage.Headline, new Vector2(0.5f, 0.89f), new Vector2(0.94f, 0.2f));
            _stage.PlaceText(_stage.Caption, new Vector2(0.5f, 0.07f), new Vector2(0.9f, 0.075f));
        }

        private static int ReadWalkStep()
        {
            bool isLeft = Keyboard.current != null
                && (Keyboard.current.leftArrowKey.wasPressedThisFrame || Keyboard.current.aKey.wasPressedThisFrame);
            bool isRight = Keyboard.current != null
                && (Keyboard.current.rightArrowKey.wasPressedThisFrame || Keyboard.current.dKey.wasPressedThisFrame);
            isLeft |= Gamepad.current != null && Gamepad.current.dpad.left.wasPressedThisFrame;
            isRight |= Gamepad.current != null && Gamepad.current.dpad.right.wasPressedThisFrame;
            return (isRight ? 1 : 0) - (isLeft ? 1 : 0);
        }

        // 村は (-x, -z) にあり、そこから時計回りに山、草原、海と並びます。
        private static float GetFieldAngle(int index)
        {
            return 225f + 90f * index;
        }

        private static Vector3 GetFieldDirection(int index)
        {
            return Quaternion.Euler(0f, GetFieldAngle(index), 0f) * Vector3.forward;
        }

        private void Device_TextureChanged(TextureId texture)
        {
            int index = _stage.Device.TextureIndex;
            if (index < _textureSounds.Length)
            {
                _audio.PlayOneShot(_textureSounds[index]);
            }

            // 固いほど重い振動、柔らかいほど細かい振動にします。
            float fullness = _stage.Device.Fullness;
            Gamepad.current?.SetMotorSpeeds(0.8f * fullness, 0.25f * (1f - fullness));
        }

        private void Field_Received(Delivered delivered)
        {
            if (delivered.WasRequested)
            {
                _fedCount++;
            }
            else
            {
                _brokenCount++;
            }

            StartCoroutine(OpenNextWishAfterReaction(delivered.Field.Value));
        }

        // 花や割れた絵馬を見る間を空けてから、次の願いを出します。
        private IEnumerator OpenNextWishAfterReaction(string field)
        {
            yield return new WaitForSeconds(2.5f);
            OpenNextWish(field);
            if (field == CurrentField && !_stage.Device.IsBiting)
            {
                ShowWish();
            }
        }
    }
}
