using UnityEngine;
using UnityEngine.InputSystem;

namespace MouthOfGod.Village
{
    /// <summary>撮影する人が、Play 中に失敗の見せ方（<see cref="WrongFoodReactions"/>）を切り替えるための部品です。</summary>
    /// <remarks>
    /// 体験者のリグの Prefab に付けます。
    /// 切り替えは、次に届いた物から効きます。すでに出ている火や、倒れた村人は、そのまま残ります。
    /// </remarks>
    public sealed class WrongFoodReactionSwitch : MonoBehaviour
    {
        [Tooltip("「パーティクル」にする操作です。")]
        [SerializeField] InputAction particles = new InputAction("Particles", InputActionType.Button, "<Keyboard>/1");

        [Tooltip("「火」にする操作です。")]
        [SerializeField] InputAction fire = new InputAction("Fire", InputActionType.Button, "<Keyboard>/2");

        [Tooltip("「村人が倒れる」にする操作です。")]
        [SerializeField] InputAction collapse = new InputAction("Collapse", InputActionType.Button, "<Keyboard>/3");

        [Tooltip("選ぶのをやめて、場面ごとの標準に戻す操作です。標準は、チュートリアルが「火と倒れる」、本編が「倒れる」です。")]
        [SerializeField] InputAction standard = new InputAction("Standard", InputActionType.Button, "<Keyboard>/0");

        [Tooltip("パーティクル → 火 → 倒れる → 標準 の順に送る操作です。ヘッドセットをかぶったまま使えるよう、右スティックの押し込みにしています。")]
        [SerializeField] InputAction next = new InputAction("Next", InputActionType.Button, "<XRController>{RightHand}/thumbstickClicked");

        [Tooltip("切り替えたあと、PC の画面に名前を出しておく秒数です。ヘッドセットの中には出ません。PC の画面を録画するときは 0 にすると出ません。")]
        [SerializeField, Min(0f)] float labelSeconds = 1.5f;

        float _labelUntil = float.NegativeInfinity;
        GUIStyle _style;

        void OnEnable()
        {
            particles.performed += Particles_Performed;
            fire.performed += Fire_Performed;
            collapse.performed += Collapse_Performed;
            standard.performed += Standard_Performed;
            next.performed += Next_Performed;
            foreach (var action in Actions) action.Enable();
        }

        void OnDisable()
        {
            foreach (var action in Actions) action.Disable();
            particles.performed -= Particles_Performed;
            fire.performed -= Fire_Performed;
            collapse.performed -= Collapse_Performed;
            standard.performed -= Standard_Performed;
            next.performed -= Next_Performed;
        }

        InputAction[] Actions => new[] { particles, fire, collapse, standard, next };

        void Particles_Performed(InputAction.CallbackContext _) => Choose(WrongFoodReaction.Particles);
        void Fire_Performed(InputAction.CallbackContext _) => Choose(WrongFoodReaction.Fire);
        void Collapse_Performed(InputAction.CallbackContext _) => Choose(WrongFoodReaction.Collapse);
        void Standard_Performed(InputAction.CallbackContext _) => Choose(null);
        void Next_Performed(InputAction.CallbackContext _) => Choose(After(WrongFoodReactions.Chosen));

        [ContextMenu("Choose Particles")] void ChooseParticles() => Choose(WrongFoodReaction.Particles);
        [ContextMenu("Choose Fire")] void ChooseFire() => Choose(WrongFoodReaction.Fire);
        [ContextMenu("Choose Collapse")] void ChooseCollapse() => Choose(WrongFoodReaction.Collapse);
        [ContextMenu("Choose Standard")] void ChooseStandard() => Choose(null);

        void Choose(WrongFoodReaction? reaction)
        {
            WrongFoodReactions.Chosen = reaction;
            _labelUntil = Time.unscaledTime + labelSeconds;
            Debug.Log($"[WrongFoodReactionSwitch] 失敗の見せ方: {NameOf(reaction)}", this);
        }

        static WrongFoodReaction? After(WrongFoodReaction? reaction) => reaction switch
        {
            null => WrongFoodReaction.Particles,
            WrongFoodReaction.Particles => WrongFoodReaction.Fire,
            WrongFoodReaction.Fire => WrongFoodReaction.Collapse,
            _ => null,
        };

        static string NameOf(WrongFoodReaction? reaction) => reaction switch
        {
            null => "標準",
            WrongFoodReaction.Particles => "1 パーティクル",
            WrongFoodReaction.Fire => "2 火",
            WrongFoodReaction.Collapse => "3 倒れる",
            _ => reaction.ToString(),
        };

        void OnGUI()
        {
            if (Time.unscaledTime >= _labelUntil) return;
            _style ??= new GUIStyle(GUI.skin.box) { fontSize = 28, alignment = TextAnchor.MiddleCenter };
            GUI.Box(new Rect(20f, 20f, 320f, 56f), NameOf(WrongFoodReactions.Chosen), _style);
        }
    }
}
