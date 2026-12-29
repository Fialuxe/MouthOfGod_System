# DevTools

Quest なしで、エディタの Play だけで体験を試すための道具です。展示では使いません。

## Quest なしで試す

1. `Assets/Scenes/Main.unity` を開き、`Quest Rig` を無効に、`Desktop Rig` を有効にします。この変更はコミットしません。
2. 本編だけを試すときは、そのまま Play します。チュートリアルから試すときは、保存してから `Assets/Scenes/Tutorial.unity` を開いて Play します。
3. Game ビューを一度クリックしてから操作します。

| キー | 操作 |
|---|---|
| W A S D | 歩きます。左 Shift を押している間は、速く歩きます |
| マウスの右ボタンを押しながら動かす | 向きを変えます |
| P | 雲を刺します |
| M（押している間） | フォークの先を口に入れます。食感が順に変わります |
| Space（押している間） | 口に入れずに、噛んだことにします |
| Enter | 決定します |
| N | いまの場面を飛ばします |
| T | チュートリアルと本編を行き来します |
| Backspace | 最初からやり直します |

食べ物は、決定したあと M を離すと生まれます。

## 部品

| 部品 | 役割 |
|---|---|
| `DesktopHead` | キーボードとマウスで動く頭です。`DesktopRig.prefab` に入っています。Quest の頭が動いているときは、何もしません |
| `FieldDiagnostics` | メニューの **MouthOfGod > Dev > Print Field Diagnostics (Play mode)** です。いま立っているフィールドと、各「立つ場所」との距離を Console に出します |
