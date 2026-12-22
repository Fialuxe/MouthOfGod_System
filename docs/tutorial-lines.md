# チュートリアルの流れとセリフ

チュートリアルは、食感を感じ分けて選べるようになるための練習です。順番・時間・影を手がかりにして解くものではありません。

## 流れ

| 段 | 食感 | 影 | 体験者がすること | 覚えること |
|---|---|---|---|---|
| 導入 | なし | なし | 動画を見て、立ち、巫女の名乗りを聞く | 世界観と、自分の役割と、巫女が誰か |
| 一 TASTE | e の 1 つ | はっきり | 雲を刺し、口に入れ、ボタンを押し、フォークを口から抜く | 操作の順番 |
| 二 CREATE | a・e の 2 つ | はっきり | りんごの食感で決定する | 食感と物の対応 |
| 三 CHOOSE | a・c・e の 3 つ | 薄い | くりの食感で決定する | 影に頼らず感じ分けること |
| 四 DELIVER | e の 1 つ | はっきり | 村の前と海の前で同じ食感を試す。そのあと、海の人に頼まれて魚を届ける | 場所で生まれる物が変わることと、狙い方 |
| 本編 | 6 つすべて | なし | 困っている人の願いに応える | なし |

- 一から三の段で生まれる物は、本編の山の前と同じです。a はくり、c はきのこ、e はりんごです。
- 四の段は、本編の規則をそのまま使います。e で決定すると、村の前ではにんじん、海の前では魚が生まれます。
- 食感が始まる位置と回る向きは、口に入れるたびにランダムに決まります。数えて当てられないようにするためです。本編も同じです。
- 影は、食感が変わってから 1 秒後に出ます。食感を先に感じてもらうためです。

## 間違えたとき

違う食感で決定すると、その食感の物が生まれます。巫女は `That is how the chestnut feels.` のように、いまの食感の名前を言います。そのあと、もう一度頼みます。

正解するまで止めることはしません。次のどちらかで先へ進みます。

- 食感の数と同じ回数だけ試したとき。二の段は 2 回、三の段は 3 回です。
- 段の時間が切れたとき。一から三の段は 90 秒、四の段は 240 秒です。

できなかった人には `Do not worry, our god. Let us go on.` と言います。ほめる文は言いません。

## 食感の選び方

**体で感じる差が大きいかどうかは、未確認です。** 見分けられるかを人で試した記録は、このリポジトリにありません。実際の食感も、#54 でまだ決まっていません。

いま根拠にできるのは、食感ごとの内容量です。値は `DeviceActuator` の Texture Amounts にあります。この値も仮です。

- **e（20 %）を軸にしました。** 村でにんじん、海で魚になる食感は、6 つのうち e だけです。
- **二の段の相手は a（100 %）です。** e との差が 80 % で、いちばん大きくなります。
- **三の段には c（60 %）を足しました。** a と e のちょうど中間で、どちらとも 40 % 離れます。

内容量の差がいちばん大きい組は a と f（0 %）です。ただし、f は村の前でかぼちゃになるので、四の段につながりません。

## 調整できる値

`Tutorial.unity` の Inspector で変えます。段ごとの値は、`Flow` の下にある各段の物に付いています。

| 値 | いま | 場所 | 根拠 |
|---|---|---|---|
| 出す食感 | 上の表 | 各段の Textures | 上の節にあります |
| 食感が入れ替わる間隔 | 4 秒 | 各段の Texture Seconds | 実機のモーターが動く時間は、長くて約 1 秒です。この速さは `MS_PER_PERCENT` で決まり、値は 10 です。4 秒からこの 1 秒を引いた 3 秒以上が、味わう時間です。本編で味わえる時間は約 1.3 秒なので、その 2 倍を超えます |
| 影の濃さ（一・二・四） | 0.75 | 各段の Shadow Opacity | 霞との明るさの比が、画像の実測で 3.4〜3.6 対 1 です。WCAG 2.1 が図形に求める 3 対 1 を超えます |
| 影の濃さ（三） | 0.35 | 同じ | 明るさの比が 1.6 対 1 です。3 対 1 を下回るように、はっきりした影の半分以下の濃さにしました |
| 影が遅れて出る時間 | 1 秒 | `Food Shadow` の Appear After Seconds | モーターが動き終わるまでの、最長の時間に合わせました |
| 影の位置と大きさ | 0.7 m 先、12 度上、0.12 m | `Food Shadow` | 字幕と同じ距離です。字幕は 20 度下に出るので、反対側に置きました |
| 四の段の時間 | 240 秒 | 四の段の Give Up Seconds | 村の前と海の前で 1 回ずつ試し、海でもう 1 回届けます。試す 2 回を 90 秒ずつ、歩かずに済む 3 回目を 60 秒と考えました。仮の値です |
| 抜くように言うまでの時間 | 一の段は 0 秒、ほかは 1.2 秒 | 各段の Pull Out Hint Seconds | 仮の値です。一の段では教えるために、すぐ言います |
| 催促 | 10 秒と、その 15 秒後 | 各段の First / Second Hint Seconds | 前からの仮の値です。根拠はありません |
| 本編の間隔 | 1.5 秒 | `MockDevice` の Switch Interval Seconds | 前からの暫定の値です。変えていません |

WCAG の基準は [Understanding SC 1.4.11](https://www.w3.org/WAI/WCAG21/Understanding/non-text-contrast.html) にあります。画面の文字や図形のための基準なので、Quest の中で同じように見えるかは未確認です。

## セリフ

声の列が「仮」の行は、2026-12-22 に入れた仮の声で鳴ります。話す速さが少し速いかもしれないため、作り直す可能性があります。「済」の行は、前からある声で鳴ります。

「無音」の行は、文を変えたか足したばかりなので、声がまだありません。長さだけを合わせた無音のファイルを置いてあります。ファイル名は「[本編の始まり、正解の花、フォークを抜く動作](start-cheer-pullout.md)」にあります。

声を替えるときは、`Assets/Audio/Voices/Miko/` に同じファイル名で上書きします。欄につなぎ直す必要はありません。

### どの段でも使う文

一から四の各段に、同じ欄があります。

| 文 | 言う条件 | 欄 | 声 |
|---|---|---|---|
| It floats before you. Pierce the glowing cloud. | 10 秒たっても刺さない | Near Cloud Voice | 仮 |
| Pierce a cloud with your fork. | さらに 15 秒刺さない | Hint Pierce Voice | 済 |
| Taste the cloud. Put it in your mouth. | 10 秒たっても口に入れない | Taste Voice | 仮 |
| Bring it to your mouth. | さらに 15 秒入れない | Hint Mouth Voice | 済 |
| Taste it slowly. Trust your mouth. | 二・三の段で、10 秒決定しない | Taste Slowly Voice | 仮 |
| When it feels right, press the button. | 二・三の段で、さらに 15 秒決定しない | Feels Right Voice | 済 |
| Press the button. The cloud will become a blessing. | 一の段の説明。四の段で 10 秒決定しない | Press Voice | 仮 |
| Go on, press the button. | 一・四の段で、なお決定しない | Go On Voice | 仮 |
| Now, pull it out! | 一の段は、決定した直後。ほかの段は、決定して 1.2 秒たっても抜かない | Pull Out Voice | 無音 |
| Follow the footprints. | 四の段で、10 秒たっても場所に着かない | Footprints Voice | 仮 |
| Go to the place that glows. | 四の段で、海の前に行かない。または別の場所で生んだ | Glowing Place Voice | 仮 |
| Do not worry, our god. Let us go on. | できないまま段が終わる | Move On Voice | 仮 |

### 食べ物の名前を言う文

生まれた直後に言います。各段の Name Voices に、食べ物の Prefab と声を組で入れます。

| 文 | 入れる段 | 声 |
|---|---|---|
| That is how the apple feels. | 一・二・三 | 無音 |
| That is how the chestnut feels. | 二・三 | 無音 |
| That is how the mushroom feels. | 三 | 無音 |
| Here, that feel becomes the carrot. | 四 | 無音 |
| Here, that feel becomes the fish. | 四 | 無音 |

### 段ごとの文

| 段 | 文 | 言う条件 | 欄 | 声 |
|---|---|---|---|---|
| 導入 | Please stand up and follow the booth staff. | 動画が終わった | Stand Up Voice | 済 |
| 導入 | Welcome, our god. I am the village shrine maiden. | 上の文の 2 秒後 | Introduce Voice | 仮 |
| 導入 | I will teach you to use your power. | 上の文のあと | Teach Voice | 仮 |
| 一 | Take your fork, and pierce the glowing cloud. | 段の始まり | Take Fork Voice | 仮 |
| 一 | Now bring it to your mouth. | 刺した | Mouth Voice | 済 |
| 一 | Can you feel it? | 口に入れた | Feel Voice | 仮 |
| 一 | Look! A blessing, born from your mouth! | 食べ物が生まれた | First Blessing Voice | 仮 |
| 二 | Now, create the apple again. | 段の始まり | Create Apple Voice | 仮 |
| 二 | When you feel the apple, press the button. | 初めて口に入れた | When You Feel Voice | 仮 |
| 二 | The apple is back! | りんごが生まれた。名前を言う文より先に言う | Back Voice | 仮 |
| 二 | Now, find the apple. | りんご以外が生まれた | Find Voice | 仮 |
| 三 | Now, the chestnut. Trust your mouth. | 段の始まり | Ask Voice | 仮 |
| 三 | The chestnut is back, too! | くりが生まれた。名前を言う文より先に言う | Back Voice | 仮 |
| 三 | Now, find the chestnut. | くり以外が生まれた | Find Voice | 仮 |
| 四 | Stand before the village, and taste a cloud. | 段の始まり | At Village Voice | 仮 |
| 四 | The village is before you, on the left. | 村の前に着かない。または別の場所で生んだ | Village Hint Voice | 仮 |
| 四 | Now, go to the sea. | 村の前で生んだ | Go To Sea Voice | 仮 |
| 四 | Now, create it here. | 初めて海の前に着いた | Create Here Voice | 済 |
| 四 | Oh, the people by the sea are troubled. They want fish. | 海の前で魚を生んだ | Troubled Voice | 済 |
| 四 | Face the one who wants it, and create the fish. | 上の文のあと、海の前にいる | Face Voice | 仮 |
| 四 | Not quite. Face the one who wants it. | 魚が 3 秒たっても届かない | Missed Voice | 仮 |
| 四 | The fish are back! | 魚が届いた | 下の節の、魚の欄 | 仮 |
| 四 | Go where they call, and create what they need. | 段の終わり | Where They Call Voice | 仮 |
| 四 | Now you are a true god. The village awaits you. | 魚を届けた人だけ | Awaits Voice | 仮 |

### 巫女の名乗り

立ってもらう文のあと、巫女が 2 文で名乗ります。操作を頼む前に、「誰か」と「何をしてくれるか」を伝えるためです。元の依頼は #357 のコメントにあります。

- 笑顔で言います。体験者を「our god」と呼び、体験者が神であることも伝えます。
- 名前の「Miko」は使いません。英語の人には、巫女のことだと伝わらないおそれがあるためです。
- 仮の声で、2 文は約 6 秒です。動画とは別の場面（`Introduction`）に分けてあるので、動画を飛ばしても名乗りは流れます。もう一度飛ばすと、名乗りも飛びます。

### 本編の始まりの文

霞が晴れてから、巫女が `The village still suffers. Now, help them all!` と言います。シナリオブックの S7 の文を元にしました。文と声は `Assets/Resources/MainOpeningSettings.asset` にあります。声は、まだ無音です。

### 恵みが戻ったときの文

欲しがっていた人に食べ物が届くと、巫女が「〇〇 are back!」と言います。何が変わったかを言葉でも伝え、変化に気づいてもらうためです。元の依頼は #392 です。

| フィールド | 文 |
|---|---|
| 村 | The pumpkins are back! |
| 村 | The carrots are back! |
| 村 | The turnips are back! |
| 村 | The tomatoes are back! |
| 草原 | The pigs are back! |
| 草原 | The sheep are back! |
| 草原 | The cows are back! |
| 海 | The shells are back! |
| 海 | The shrimp are back! |
| 海 | The fish are back! |
| 山 | The mushrooms are back! |
| 山 | The apples are back! |
| 山 | The chestnuts are back! |

- 文と声は、食べ物の Prefab（`Assets/Prefabs/Food/`）の `FoodItem` にあります。欄は Back Line と Back Voice です。
- 本編と四の段が、同じ文と声を使います。
- 違う物が届いたときは言いません。
- 続けて届いたら、前の文を 1 秒は見せてから、新しい文に切り替えます。
- 二の段と三の段だけは「The apple is back!」のように 1 つの形で言います。ここでは、食べ物を 1 つ生むだけだからです。
- 鶏は、欲しがる人がまだいないので、文を入れていません。

### 声の作り直し

仮の声は 40 本です。ほかに、声のない無音のファイルが 7 本あります。ElevenLabs の「Ivy」の利用条件は確認済みで、作り直してよいと決まっています。

ElevenLabs の鍵も、声を作るスクリプトも、このリポジトリにはありません。声は、ElevenLabs を使える人が作る必要があります。

`Assets/Audio/Voices/ElevenLabs/` のファイル名に、設定らしい値が残っています。速さは 100（1 本だけ 92）、安定は 33、類似は 80、誇張は 0 と読めます。前からある巫女の声が同じ設定かどうかは、未確認です。

仮の声は、本によって音量が違います。平均の音量は、いちばん大きい `Back_Tomato` が -12 dB で、いちばん小さい `Tutorial1_Feel` が -24 dB です。

## 点検で見つけたこと

### 直したこと

| 見つけたこと | 直した所 |
|---|---|
| 食感が毎回 a から同じ順に始まり、数えれば当てられました | `MockDeviceLogic.BeginBite` で、始まりと向きをランダムにしました |
| 棒の先端に食感の名前が文字で出て、読めば当てられました | `MockDeviceModel` の Show Label を、ふだんはオフにしました |
| 影が柱や木の台に重なると、ほとんど見えませんでした | `FoodShadow` で、影の後ろに霞を敷きました |
| トマトとりんごの影が似ていて、見分けにくい形でした | 一から三の段の物を、山の前の 3 つに替えました |
| 真下を見ると、影が字幕に重なりました | 影は、見下ろす角度が 55 度を超えると止めました。字幕は足元の側へ回るので、重なりません |
| 口に入れたまま段を飛ばすと、食感より先に影が出ることがありました | `FoodShadow.Show` で、待つ時間を数え直すようにしました |
| 四の段で先に海へ行くと、頼む前の魚が「届いた」と数えられました | `Tutorial4Deliver` で、海の記録を頼んだ時から始めました |
| 四の段で、海では魚になると知る前に、魚を頼んでいました（#404） | 海の前で一度作り、`Here, that feel becomes the fish.` と聞いてから頼むようにしました |
| 頼まれる前に試した食べ物でも、失敗の音が鳴り、村人が驚きました | 失敗の見せ方が None の間は、音も驚きも出さないようにしました |

### 残っていること

- **影を待てば、二の段と三の段は解けます。** 三の段の影は薄くても、形は読めます。三の段だけでは、影に頼らず感じ分けたとは言えません。影をまったく見ずに選ぶのは、本編が初めてです。
- **二の段は、1 回間違えれば消去法で分かります。** 食感が 2 つなので、残りがりんごです。
- **四の段の食感は 1 つなので、選ぶ必要がありません。** 場所の違いと狙い方だけを練習します。

### 流れの表になかったので補ったこと

| 補ったこと | 理由 |
|---|---|
| 三の段で頼む物を、くりにしました | 表には「頼まれた物」とだけあります。りんごのままだと、二の段と同じ食感で決定するだけで済みます |
| 試せる回数を、食感の数までにしました | 正解を出すまで止めないためです |
| 四の段の時間を、240 秒にしました | 2 か所で試し、もう 1 回届けるので、90 秒では途中で切れやすくなります |
| 影の後ろに、霞を敷きました | 背景で影の濃さが変わるのを防ぎます。[シナリオブック](scenario-book.md) の「霞の中に見せます」に合わせました |

## 確かめたことと、未確認のこと

自動プレイで、次のことを確かめました。Unity エディタで、フォークと頭をコードで動かしています。

- 何もしない・正しくやる・間違える・外す・飛ばして行き来する、のどれでも止まらずに進みます。
- 間違えると、生まれた物の名前を言います。できなかった人をほめません。
- 影は、食感が変わった 1 秒後に出ます。食べた後と、本編では出ません。
- 本編に入ると、食感が 6 つに戻ります。

次のことは、未確認です。

- a・c・e を、人が食感だけで区別できるか。
- 4 秒が、味わうのに足りるか。
- 影と霞が、Quest で見やすいか。
- 初めての人が、セリフだけで動けるか。

## まだ決めていないこと

次の 2 つは未定です。前の作りのままにしています。

- **声を途中で切るか**: いまは、次のセリフが来ると 1 秒で切れます。
- **立ってもらう文**: いまは `Please stand up and follow the booth staff.` です。

関係する Issue は次のとおりです。

- #357
- #359
- #390
- #394
