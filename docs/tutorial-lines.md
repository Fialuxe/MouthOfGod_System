# チュートリアルのセリフ表

巫女のセリフを、文だけでなく「いつ言い、次に何が起きるか」まで直すための表です。「いま」「現在の文」と行番号は、直す前（コミット `a00a4b7`）のコードを指します。

## 実装の状況（2026-12-22）

**一から四の段は、おすすめの案で実装しました。** 決まったことと、残っていることは次のとおりです。

| 決めること | 状況 |
|---|---|
| 1 場所の教え方 | A に決まり、実装しました |
| 2 噛む操作 | A に決まり、実装しました。手の操作はもう使いません |
| 3 声 | 今の声を聞いてから決めます。文が変わった行は、字幕だけで出ます |
| 4 字幕 | #390 で決めます |
| 5 声を途中で切るか | 未定です。今までどおり 1 秒で切れます |
| 6 立ってもらう文 | 未定です。今の文のままです |
| 7 巫女の名乗り | 未定です。まだ言いません |

実装したときに、表から変えた所が 4 つあります。

- **三と四の段でも、刺す・口に入れる・決定する催促を出します。** 一の段と同じ文です。動かない人に、最長 90 秒黙ることをなくすためです。
- **三の段の催促で、同じ文を言い直すのをやめました。** 上と同じ催促に替えました。
- **場所の範囲の外で決定した人に、`Go to the place that glows.` と言います。** 何も生まれず、黙ったままになるのを防ぎます。
- **一の段で、早くフォークを口から出した人に、口へ入れる催促を出します。** 食感が止まり、先へ進めなくなるためです。

関係する Issue は次のとおりです。

- #357
- #359
- #394

## 要約

**いちばん大きい問題は、文ではなく接続にあります。** 特に次の 5 つは、文を書き換えるだけでは直りません。

1. **りんごの食感を覚えても、本編で役に立ちません。** 二の段では 2 番目の食感でりんごが生まれます。本編では、同じ食感からりんごは生まれません。
2. **場所で食べ物が変わることを、体験者は一度も見ません。** 三と四の段では、どこに立っていても 5 番目の食感で魚が生まれます。セリフも「恵みは立っている場所に落ちる」と説明しています。実際は、顔を向けた方へ飛びます。
3. **噛む操作を、だれも説明していません。** 食感は、左手を握ると始まります。フォークを口に入れるだけでは始まりません。
4. **外したときに、巫女が黙る場合があります。** 魚は、困っている人から 0.2 m 以内に落とす必要があります。離れて落ちると、魚は消えて、巫女は何も言いません。
5. **できなくても、できたことにして進みます。** 三の段は、魚が生まれていなくても、90 秒たつと「That's the fish」と言います。

**「Bring it to your mouth」が何度も出るのは、二の段です。** 刺したまま口に運ばないと、15 秒ごとに 6 回出ます。一の段で繰り返すのは 1 回だけです。

**おすすめの案** は、1 つの食感を 3 つの段で使う形です。

| 段 | 体験者がすること | 生まれる物 |
|---|---|---|
| 二 | 5 番目の食感を覚える | りんご |
| 三 | 同じ食感を、村の前で試す | にんじん |
| 四 | 同じ食感を、海の前で試す | 魚 |

三と四の段は、本編とまったく同じ規則で動きます。二の段のりんごも、本編の山の前と同じ食感です。

**変更が大きい行** は次の 6 つです。

| 行 | 変わること |
|---|---|
| `t1-good` | 食べ物が生まれた驚きを、ここで言います |
| `t2-remember` | 目当ての食感を、2 番目から 5 番目に変えます |
| `t3-which-feel` | 「魚の食感を選ぶ」から「りんごの食感をもう一度試す」に変えます |
| `t3-fish-here` | 事実と違う説明をやめ、場所の違いを伝えます |
| `t4-here` | 顔を向ける方を伝えます |
| `t4-not-here` | 場所の間違いと、狙いの間違いを分けます |

## 決めてほしいこと

おすすめを先頭に書きました。

| # | 決めること | 候補 | 変わる行 |
|---|---|---|---|
| 1 | 場所で食べ物が変わることを、どう教えるか | **A: 今いる所で一度試してから、海へ行く**。違いを自分の目で見られます。B: 試さずに海へ行く。短くなりますが、違いは言葉でしか伝わりません。C: 今の仕組みのまま文だけ直す。本編と違う規則を教え続けます | 二・三・四の段 |
| 2 | 噛む操作をどうするか | **A: 雲の付いたフォークを口に入れたら、食感を始める**。説明が要りません。本編の操作も変わります。B: 左手を握る操作を残し、1 行足す | `t1-changing`、`t1-chew` |
| 3 | 声をどうするか | **A: 新しい文も同じ声で作る**。新しい声は最大 28 本です。決定 2 が B なら 29 本です。B: 変えた行だけ声をなくす。声のある行とない行が混ざります。C: 全部字幕だけにする | 声の列が「新」の行 |
| 4 | 字幕を出すか（#390） | **この作業では決めません**。文は、声だけでも字幕だけでも通じるように書きました。声も字幕もない形は成り立ちません | なし |
| 5 | 操作が速いとき、声を切ってよいか（#359） | **A: 今までどおり切る。ただし残りが 0.5 秒以下なら言い切る**。操作にすぐ応えます。B: 必ず言い切る。速い人への反応が最大 3 秒ほど遅れます | 全部 |
| 6 | 立ってもらう文 | **A: `Please rise, and come to the altar.`** 展示でも撮影でも使えます。B: `Please rise. Your village needs you.` 物語に寄りますが、行き先が分かりません。C: 今の文を、声なしの案内にする。展示の人だけに向いた文です | `prologue-stand-up` |
| 7 | 巫女の名乗り | **A: `Welcome, our god. I am the shrine maiden here.`** だれなのかが分かります。B: `Long time no see, our god!` 試験用のコードにある文です。くだけた言い方で、ほかのセリフと合いません。C: 名乗らない。#357 のコメントの「いやあんた誰」が残ります | `t1-greet` |

決定 1 で B か C を選んだときの文は、「案 B・C のときの文」にあります。

### 決めなくても直せること

次の 7 つは、上の答えがどうなっても直せます。

- 同じ催促を何度も言わない。
- 時間切れのときに、うそを言わない。
- もう済んだ操作を頼まない。
- 違う物を生んだときと、狙いが外れたときに、必ずひと言返す。
- 目当ての場所にもう立っている人に、「歩いて」と言わない。
- `texture` と `feel` を、`feel` にそろえる。
- 文を変えた行の古い声を外す。外し忘れると、字幕と違う文を声が話します。

## 完了条件

この段階の目的は、文と接続をどう直すかを判断でき、次の段階で迷わず実装できることです。終わりの条件を次のように決めました。

1. いまのコードにあるセリフが全行載り、条件の根拠がファイルと行で分かる。
2. 各段で、操作しない・速い・間違える・正しくやる・飛ばす・移る場合の結果が分かる。
3. セリフが教えることと、本編の規則が合うかを確かめてある。
4. 直す文に、長さ・声の有無・言い回しの根拠がある。
5. 人が決めることと、決めなくても直せることが分かれている。
6. 修正案を、今と同じ計算に通し、大事な文が切れないことを確かめてある。
7. 次の段階で触るファイルと順番が分かる。

## Issue の内容と、いまのコードの違い

| Issue に書いてあること | いまのコード |
|---|---|
| #357: セリフは `Assets/Resources/Prefabs/Tutorial/` の Prefab に `MikoLineBook` として入っている | その仕組みはもうありません。文は `Assets/Scripts/Flow/Chapters/` の C# に直接書いてあります |
| #357: 3 行が文の途中で切れている | コードの文は 3 行とも最後まであります。切れているのは Issue の表だけです |
| #357: 23 行ある | 24 行あります。`Tutorial3Recognize.cs:56` の「もう海に届いた」のセリフが表にありません |
| #359: 今は声がない | 声は 25 本入っています。`Assets/Audio/Voices/Miko/` にあり、チュートリアルの全行につながっています |
| #359: 0.5 秒の足し算は `MikoSpeech.cs` の 144 行目 | 122 行目です |
| #394: ずっと言われる | 二の段だけで 15 秒ごとに繰り返します（`Tutorial2Spawn.cs:38`） |

`id` はコードから消えています。この表では、照らし合わせるために #357 の `id` を使います。

`docs/decisions.md` の 2026-10-25 の記録も、いまと違います。「e はリンゴ、f は魚で、どこでも生まれる」とありますが、いまは食べ物の Prefab が場所ごとに決めています。

## いまの仕組み

### 声と字幕

- 1 行の長さは「声の長さ + 0.5 秒」です（`MikoSpeech.cs:122`）。
- 声がないときは「文字数 × 0.06 + 1.5 秒」です。最短は 2 秒です（`MikoSpeech.cs:124`）。
- 話している途中で次のセリフが来ると、今のセリフは出てから 1 秒で切れます（`MikoSpeech.cs:42, 85`）。声も止まります。
- 待てるセリフは 1 つだけです。新しいセリフが来ると、待っていた物は捨てます（`MikoLineQueue.cs:22`）。
- `Miko.Say` は話し終わるまで待ちます。`Miko.SayNow` は待ちません（`Flow/Miko.cs:25, 38`）。
- 場面が終わるか飛ばされると、声はすぐ止まります（`TutorialHandler.cs:214`）。

### 食感と食べ物

食感は 6 つです。噛み始めると必ず 1 番目から始まり、1.5 秒ごとに次へ進みます。6 番目の次は 1 番目に戻ります（`MockDeviceLogic.cs:52–87`）。

生まれる物は、立っている場所と食感の組で決まります（`FoodSpawner.cs:141–150`、`Assets/Prefabs/Food/` の `births`）。

| 食感 | 村の前 | 海の前 | 山の前 | 草原の前 | 二の段 | 三・四の段 |
|---|---|---|---|---|---|---|
| 1（a） | トマト | 貝 | くり | にわとり | トマト | 場所どおり |
| 2（b） | トマト | 貝 | くり | にわとり | **りんご** | 場所どおり |
| 3（c） | かぶ | えび | きのこ | 羊 | かぶ | 場所どおり |
| 4（d） | にんじん | えび | きのこ | 豚 | にんじん | 場所どおり |
| 5（e） | にんじん | **魚** | **りんご** | 豚 | にんじん | **どこでも魚** |
| 6（f） | かぼちゃ | **魚** | **りんご** | 牛 | かぼちゃ | 場所どおり |

- 二の段の割り当ては、`Tutorial2Spawn.cs:30` と `TutorialRoom` の Blessings にあります。
- 三と四の段の割り当ては、`Tutorial3Recognize.cs:35` と `Tutorial4Deliver.cs:41` にあります。
- 5 番目の食感は、4 つの場所すべてで違う物になります。場所の違いを教えるのに向いています。
- どの場所の範囲にもいないと、決定しても何も生まれません。

### 立つ場所と、届く条件

- 部屋の正面では、左が村の範囲、右が海の範囲です。境目は体験者の真正面にあり、すき間は約 9 cm です。**一歩で村にも海にも入ります。**
- 食べ物は、顔を向けた方へ秒速 2 m で飛びます（`FoodSpawner.cs:153`）。
- 届くには、困っている人から水平に 0.2 m 以内へ落ちる必要があります（`DeliveryZone.cs:45`）。離れて落ちると消えて、届いた知らせも出ません。

### 段の順番

1. 導入の動画が 53 秒流れます。
2. 一から四の段が続きます。各段は 90 秒で打ち切ります（`Chapter.cs:14`）。
3. 台の村と海は、三の段が始まるとせり上がります（`TutorialRoom.cs:108`）。
4. 四の段のあと、障子が開き、霞に包まれて本編へ移ります。この間の約 6.5 秒は無言です。

飛ばす・やり直す・行き来する操作は、[チュートリアルの部屋](tutorial-room.md) の「Play 中の操作」にあります。

### 変えてはいけない物と、変えてよい物

| 変えてはいけない | 変えてよい |
|---|---|
| 飛ばしたとき、声がすぐ止まること | 1 秒で切る値、0.5 秒の足し算 |
| 90 秒で必ず先へ進むこと。展示と撮影が止まるためです | 催促の間隔と回数 |
| 食べ物は、場所と食感で決まること。本編の規則です | 二の段で、どの食感をりんごにするか |
| 食べ物は、狙って飛ばすこと。2026-10-25 の決定です | 三の段で「どこでも魚」にしていること |
| 巫女がいなくても体験が止まらないこと | 一の段だけが驚きなしで終わること |

「どこでも魚」は、食感が 3 つだった頃に、村の前で魚が生まれず止まったために入りました。いまは海の前へ行けば必ず生まれるので、残す理由がありません。

## 接続が甘い所

| # | どこ | なぜ甘いか | 体験者にどう見えるか | 直し方 |
|---|---|---|---|---|
| 1 | 二の段から本編 | 2 番目の食感は、本編ではりんごになりません | 「覚えて」と言われた食感が、本編で外れます | 目当てを 5・6 番目にします |
| 2 | 三の段の「Which feel was the fish?」 | 魚は一度も生まれていません。二の段の 5 番目はにんじんでした | 知らないことを、忘れたように言われます | りんごの食感を試してもらいます |
| 3 | 三の段の終わり | 食べ物は顔の方へ飛びます。立つ場所が決めるのは、何が生まれるかです | 間違った規則を覚えます | 「場所ごとに恵みが違う」に変えます |
| 4 | 一の段の「Keep it in your mouth」 | 食感は左手を握ると始まります（`MockDevice.cs:104`）。コントローラなら右トリガーです | 口に入れても何も起きません。最長 90 秒、無言で待ちます | 決定 2 で直します |
| 5 | 一の段の決定 | 決定すると食べ物が生まれますが、「Good.」だけで終わります。二の段で初めて「Look!」と言います | 初めての驚きに、巫女が反応しません | 驚きを一の段に移します |
| 6 | 一の段で早く決定した人 | 食感が 3 回変わる前の決定を数えません（`Tutorial1Fork.cs:43–47`） | 食べ物が生まれたのに、「ボタンを押して」と言われます | 早い決定も成功にします |
| 7 | 二の段の「Try it again」 | りんごは、まだ一度も試していません | 何をもう一度なのか分かりません | 「りんごを生んで」と頼みます |
| 8 | 二の段の「Wait for the apple」 | 生まれる物の影は、いまの部屋にはありません。何を目印に待つのか伝わりません | 当てずっぽうになります | 順番を手がかりにします |
| 9 | 三の段の最初の 5 秒 | 「troubled」を話し終わるまで、生まれた物を見ていません（`Tutorial3Recognize.cs:37, 44`） | 早く生んだ人は、無視されます | 話している間も受け取ります |
| 10 | 三の段の時間切れ | `landed` が空でも、魚の文を言います（52–62 行目） | 魚がないのに「That's the fish」と言われます | 時間切れの文に分けます |
| 11 | 四の段で狙いが外れた | 届いた知らせが出ないので、何も言いません | 正しい物が、理由なく消えます | 生まれて 3 秒で届かなければ、「惜しい」と言います |
| 12 | 四の段で、海に違う物が届いた | 欲しがり直すだけで、黙っています（62 行目） | 村人が倒れても、巫女が何も言いません | ひと言返します |
| 13 | 四の段の「Not here」 | 海に立ったままだと、1 秒後に「Now, create it here.」に切り替わります（52・65 行目） | 「ここではない」「ここで」と続けて言われます | 場所の間違いだけに使います |
| 14 | 四の段の始まり | もう海の範囲にいる人にも「Walk」と言い、1 秒で切ります | 歩き出そうとした瞬間に、話が変わります | 海にいれば、この行を飛ばします |
| 15 | 三の段で魚がたまたま届いた | 四の段が締めの 1 行だけになります（`Tutorial4Deliver.cs:27`） | 海の前へ行くことを習わないまま、終わります | 案 A では、三の段で場所の説明を必ず聞きます |
| 16 | 四の段の時間切れ | 届けていなくても「true god」と言います | ほめられる理由が分かりません | 締めを分けます |
| 17 | 動画から一の段 | 名乗りがなく、案内の次に命令が来ます | 「いやあんた誰」となります（#357 のコメント） | 名乗りを足します |
| 18 | 四の段から本編 | 障子が開く理由を、だれも言いません | 終わったのか、続くのか分かりません | 最後の文で、村が待っていると伝えます |

## セリフ表

- **問題** の印は、文 = 文面、接 = 接続、時 = タイミングです。
- ファイル名は `Assets/Scripts/Flow/Chapters/` の中です。
- 修正案は、決定 1 が A、決定 2 が A のときの物です。
- 声の列は、「済」がいまの声を使える行、「新」が作り直す行です。

### 導入

| id | 現在の文 | 言う条件と根拠 | そのときの体験者 → 次 | 問題 | 修正案 | 声 | 理由 |
|---|---|---|---|---|---|---|---|
| prologue-stand-up | Please stand up and follow the booth staff. | 動画が終わった直後。`Prologue.cs:18` | 座って動画を見終えた → 2 秒後に一の段 | 文: 物語の外の言葉です。撮影では、案内の人がいません | `Please rise, and come to the altar.` 候補は決定 6 | 新 | 動画の「You shall become the god」から、物語のまま動いてもらえます |

### 一の段 TASTE

| id | 現在の文 | 言う条件と根拠 | そのときの体験者 → 次 | 問題 | 修正案 | 声 | 理由 |
|---|---|---|---|---|---|---|---|
| t1-greet（新） | なし | なし | 部屋を見回す → 雲の説明 | 接: 名乗りがありません | 段の最初に言い切ります。`Welcome, our god. I am the shrine maiden here.` 候補は決定 7 | 新 | 動画を飛ばしても名乗りが残るように、導入ではなく一の段に置きます |
| t1-pierce | Take the fork in your hand. Pierce that glowing cloud. | 段の始まり。`Tutorial1Fork.cs:24` | 光る雲を見る → 刺すと 0.5 秒後に次へ | 時: 2 文あり、速い人は 1.3 秒で切れます | `Take your fork, and pierce the glowing cloud.` もう刺していれば言いません | 新 | 1 文にして、短くします |
| t1-pierce-1（新） | なし。10 秒で雲だけが近づきます（27 行目） | なし | 雲を刺せずにいる → 刺すまで待つ | 接: 残りの 80 秒、巫女は黙っています | 10 秒で `It floats before you. Pierce the glowing cloud.` 同時に雲を寄せます | 新 | 光る物がどこにあるかを足します |
| t1-pierce-2（新） | なし | なし | 同上 | 同上 | さらに 15 秒で `Pierce a cloud with your fork.` あとは雲の光だけにします | 済 | いちばん短い言い方です。`Tutorial2_HintPierce.mp3` を使えます |
| t1-mouth | Now bring it to your mouth. | 刺して 0.5 秒後。33 行目 | フォークに雲が付いた → 口に入れると次へ | 時: 速い人は 1 秒で切れます | 文はそのままです。もう口に入っていれば言いません | 済 | 正しく、短い文です |
| t1-mouth-again | Bring it to your mouth. | 10 秒たっても口に入れない。36 行目 | 雲を付けたまま止まっている → 入れるまで待つ | 文: 直前とほぼ同じ文です | 10 秒で `Taste the cloud. Put it in your mouth.`、さらに 15 秒で今の文 | 新・済 | 1 回目で目的を伝え、2 回目で短くします |
| t1-chew（決定 2 が B のときだけ） | なし | なし | 口に入れた → 左手を握る | 接: 操作の説明がありません | 口に入れた直後に `Squeeze your left hand to chew.` 6 秒動かなければ、もう 1 回だけ言います | 新 | 左手を握ると噛む操作なので、`squeeze` と `chew` を分けて言います |
| t1-changing | Keep it in your mouth. Feel it? The texture keeps changing. | 口に入れて 0.5 秒後。42 行目 | 食感を感じる → 3 回変わると次へ | 文: ここだけ `texture` です。時: 3 文で 4.4 秒あります | `Can you feel it? The feel keeps changing.` | 新 | 掛け軸の「The feel changes.」とそろえます |
| t1-button | When it feels right, press the button. | 食感が 3 回変わったあと。46 行目 | 口に含んでいる → 決定で次へ | 接: 先に決定した人にも言います | 文はそのままです。もう決定していれば言いません | 済 | 正しい文です |
| t1-button-1（新） | なし | なし | 押さずに待っている → 決定まで待つ | 接: 最長 90 秒、催促がありません | 10 秒で `Press the button. The cloud will become a blessing.`、さらに 15 秒で `t1-button` | 新・済 | 押すと何が起きるかを足します。ボタンの場所は未定なので言いません |
| t1-good | Good. | 決定のあと。時間切れでも言います。51 行目 | 口から食べ物が出た → 2 秒後に二の段 | 接: 食べ物に触れません。何もしなくてもほめます | 決定した人だけに `Look! A blessing, born from your mouth!` | 新 | いちばん驚く瞬間に言います |

### 二の段 CREATE

目当ての食感を、`placeholder-b` から `placeholder-e` と `placeholder-f` に変えます。

| id | 現在の文 | 言う条件と根拠 | そのときの体験者 → 次 | 問題 | 修正案 | 声 | 理由 |
|---|---|---|---|---|---|---|---|
| t2-remember | Remember the apple the villagers offered? Pierce a cloud and put it in your mouth. | 一の段を自分で終えていないとき。`Tutorial2Spawn.cs:35` | 台を見る → 刺すと次へ | 時: 頼みが 2 つあり、4.9 秒かかります | `Now, create the apple the villagers once offered you.` | 新 | 動画に、供えられたりんごが出ています。操作は催促の行で教えます |
| t2-remember-short | Remember the apple the villagers offered? Try it again. | 一の段を自分で終えたとき。33 行目 | 同上 | 文: 「again」が事実と違います | 上の行と 1 つにします | なし | 分ける理由がなくなります |
| t2-hint-pierce | Pierce a cloud with your fork. | 刺すまで 15 秒ごと。37 行目 | 刺さずにいる → 刺すまで待つ | 時: 同じ文が 6 回出ます | 一の段と同じ 2 つを、10 秒とその 15 秒後に 1 回ずつ | 済 | 2 回で伝わらない人は、同じ文では動けません |
| t2-hint-mouth | Bring it to your mouth. | 口に入れるまで 15 秒ごと。38 行目 | 雲を付けたまま止まっている → 入れるまで待つ | 時: **#394 の原因です。** 6 回出ます | 一の段と同じ 2 つを 1 回ずつ。あとは黙ります | 済 | 同上 |
| t2-wait-apple | As the feel changes, so does the blessing. Wait for the apple. | 口に入れた直後と、20 秒ごと。41・46 行目 | 食感を感じる → 決定で次へ | 文: 何を目印に待つのか分かりません。時: 最大 5 回出ます | 1 回目 `Be patient. The apple comes late.` 15 秒後 `Each feel brings a different blessing. Wait for the apple.` さらに 15 秒後 `The fifth feel is the apple.` | 新 | 食感は必ず 1 番目から始まるので、順番が確かな手がかりになります |
| t2-wrong | That too is a blessing — but now, the apple. | りんご以外が生まれるたび。48 行目 | 別の物を見る → もう一度刺す | 時: 何度でも同じ文です | 1 回目は今の文。2 回目 `Not yet. Wait a little longer.` 3 回目から `The fifth feel is the apple.` | 済・新 | 外れは 1〜4 番目だけになるので、「もう少し待って」が必ず正しくなります |
| t2-born | Look! A blessing is born from your mouth! Remember that feel. | りんごが生まれて 0.5 秒後。56 行目 | りんごを見る → 1.5 秒後に三の段 | 接: 驚きは一の段で済んでいます。覚える食感が本編と合いません | `The apple! Remember this feel.` | 新 | 三と四の段で、本当に使います |

### 三の段 CHOOSE

「どこでも魚」の割り当てを外します。この段だけは、失敗の見せ方を `None` にします。頼まれて試した人の前で、村人を倒さないためです。

| id | 現在の文 | 言う条件と根拠 | そのときの体験者 → 次 | 問題 | 修正案 | 声 | 理由 |
|---|---|---|---|---|---|---|---|
| t3-troubled | Oh, the people by the sea are troubled. They want fish. | 段の始まり。`Tutorial3Recognize.cs:37` | 村と海がせり上がるのを見る → 話し終わると次へ | 接: 話している間に生まれた物を無視します | 文はそのままです。話している間も、生まれた物を受け取ります | 済 | 困っている人と欲しい物が、1 回で分かります |
| t3-which-feel | Pierce a new cloud. Which feel was the fish? | 上の直後。41 行目 | 雲を刺す → 何かが生まれると次へ | 接: 魚の食感は、まだ知りません | `Try the feel of the apple again.` 二の段でりんごを生んでいない人には `Pierce a cloud, and see what this place gives.` 何も生まれなければ、15 秒後に言い直し、さらに 15 秒後に `t1-pierce-2` を言います | 新 | 知っている食感で試すから、場所の違いに気づけます |
| t3-wrong | Not that one. Which feel was the fish? | 魚以外が生まれるたび。47 行目 | 別の物を見る → もう一度刺す | 接: 魚を当てるまで繰り返します | なくします。下の行に置き換えます | なし | 何が生まれても、この場所の恵みです |
| t3-fish-here | That's the fish — but blessings fall where you stand. Fish belong in the sea. | 魚が生まれて 3 秒後。62 行目 | 魚の行方を見る → 話し終わると四の段 | 文: 事実と違います。接: 時間切れでも言います | 村の前なら `A different blessing! Each place has its own.` 海の前で魚なら `A fish! By the sea, that feel brings fish.` | 新 | 目の前の結果に、規則を 1 つだけ添えます。待って言い切るので、速い人でも切れません |
| t3-already-delivered | Oh! The fish reached the sea already. Splendid! | 魚が 3 秒以内に海に届いた。56 行目 | 海の人が喜ぶ → 四の段は締めだけ | 文: `already` があるので、現在完了が自然です。#357 の表にない行です | 海の前の文を言ってから `Splendid!` に続けます。四の段は、今と同じで締めだけにします | 済 | 規則を聞かないまま終わる人をなくします |

### 四の段 DELIVER

| id | 現在の文 | 言う条件と根拠 | そのときの体験者 → 次 | 問題 | 修正案 | 声 | 理由 |
|---|---|---|---|---|---|---|---|
| t4-walk | Walk to the sea, and create the fish there. | 段の始まり。`Tutorial4Deliver.cs:45` | 光る海と足あとを見る → 海の前に着く | 接: もう海にいる人にも言い、1 秒で切れます | 海にいなければ `Now, go to the sea.` いれば言いません | 新 | 掛け軸に「Walk to the sea.」が出ているので、短くできます |
| t4-walk-1・2（新） | なし | なし | 動かない → 着くまで待つ | 接: 最長 90 秒、催促がありません | 15 秒で `Follow the footprints to the sea.` さらに 15 秒で `Go to the place that glows.` | 新 | 足あとと光は、もう出ています |
| t4-here | Now, create it here. | 海の前に立ったとき。56 行目 | 海の人が見える → 魚が届くまで待つ | 接: 顔を向けて飛ばすことを、だれも教えません | 続けて 2 つ言います。`Here, that same feel brings fish.` と `Face the one who wants it, and create the fish.` 二の段でりんごを生んでいない人には、1 つ目を `Here, wait for the fish. It comes late.` にします | 新 | 魚は 5 番目なので、決定まで 6 秒以上あります。その間に聞けます |
| t4-not-here | Not here — go to the place that glows. | 海以外に届いたとき。65 行目 | 別の所に落ちた → 作り直す | 接: 海に立っていると 1 秒で切れます | 海の範囲から出ているときだけ `Go to the place that glows.` 海にいるなら、下の行にします | 新 | 立つ場所の間違いと、狙いの間違いを分けます |
| t4-miss（新） | なし | なし | 魚が消えた → 作り直す | 接: 正しい物が黙って消えます | 魚が生まれて 3 秒で届かなければ `So close! Let it fall beside the one who wants it.` | 新 | 0.2 m 以内に落とす必要があると伝えます |
| t4-wrong（新） | なし。62 行目は黙っています | なし | 貝やえびが出た → 作り直す | 接: 反応がありません | `Not yet. Wait a little longer.` | 新 | 海の前の外れは 1〜4 番目だけなので、必ず正しい助言です |
| t4-splendid | Splendid! | 魚が届いた直後。71 行目 | 海の人が喜ぶ → 締め | なし | そのままです | 済 | 短く、すぐ出ます |
| t4-true-god | Find what each place needs, go there, and create it. Now you are a true god. | 段の終わり。時間切れでも言います。75・30 行目 | 台の前で聞く → 障子が開く | 文: 頼みが 3 つ並び、6.4 秒あります。接: できなくてもほめます | 2 行に分けます。`Go where they call, and create what they need.` と `Now you are a true god. The village awaits you.` 時間切れなら、2 行目を言いません | 新 | 最後の文が、障子が開く理由になります |

### 時間切れのときの 1 行

| id | 文 | 言う条件 | 声 | 理由 |
|---|---|---|---|---|
| common-move-on（新） | `Do not worry, our god. Let us go on.` | どの段でも、90 秒たって終わるとき | 新 | 何もしていない人をほめず、責めもしません |

### 案 B・C のときの文

決定 1 で A 以外を選んだときだけ使います。

| 行 | 案 B（すぐ海へ行く） | 案 C（文だけ直す） |
|---|---|---|
| 二の段の食感 | A と同じで 5・6 番目 | 今のまま 2 番目 |
| t2-wait-apple | A と同じ | `Do not wait long. The apple comes early.` |
| t2-born | A と同じ | `The apple!` 本編で使えないので、「覚えて」とは言いません |
| t3-which-feel | `Go to the sea. Each place has its own blessing.` 海に着いてから雲を刺してもらいます | `Try each feel, and find the fish.` |
| t3-wrong | `Not yet. Wait a little longer.` | 同じ文 |
| t3-fish-here | `A fish! By the sea, that feel brings fish.` | `A fish! Now, take one to the sea.` |
| 四の段 | A の `t4-here` の 2 つ目から始めます | A と同じ。ただし `Here, that same feel brings fish.` は使えません |

案 C でも、`Each place has its own blessing.` と言うことはできます。ただし、その場で見える物と合わないので、すすめません。

## 場合ごとに起きること

秒数は、コードの待ち方と声の長さを写した計算の結果です。Unity の Play で測った値ではありません。速い人は、雲に 0.8 秒、口に 0.6 秒かかるとしました。

### 導入

| 場合 | いま | 修正案 |
|---|---|---|
| 操作しない・遅い | 立たなくても、約 5 秒で一の段へ進みます | 同じです |
| 速い | 操作がないので、切れません | 同じです |
| 間違える | 操作がないので、起きません | 同じです |
| 正しくやる | 立って台の前へ行きます | 同じです |
| 飛ばす | 動画と一緒に、立つ案内も消えます | 名乗りは一の段にあるので残ります |
| 本編から戻る・やり直す | 53 秒の動画から始まります | 同じです |

### 一の段

| 場合 | いま | 修正案 |
|---|---|---|
| 操作しない | 最初の 4 秒だけ話し、90 秒まで無言です。そのあと 4 行が 11 秒に詰まり、2 行は出ません。最後に「Good.」と言います | 10 秒と 25 秒に催促します。90 秒で「心配しないで」と言います |
| 刺すが、口に運ばない | 催促は 1 回です。90 秒で「Good.」と言います | 催促は 2 回で、文が違います |
| 噛まない（左手を握らない） | 約 80 秒、無言です | 決定 2 で直ります |
| 速い | `pierce` は 1.3 秒、`mouth` と `button` は 1.0 秒で切れます | 説明は切れますが、もう済んだ操作です。`Look!` は最後まで出ます |
| 間違える | 早く決定すると、生まれた物を無視されます | 早い決定も成功です |
| 正しくやる | 食べ物が出て「Good.」 | 食べ物が出て「Look!」 |
| 飛ばす | 声が止まり、二の段で長い説明になります | 声が止まり、同じ文で始まります。操作は催促で教えます |
| やり直す・行き来する | 覚えたことが消え、導入に戻ります | 同じです |

### 二の段

| 場合 | いま | 修正案 |
|---|---|---|
| 操作しない | 同じ催促が 6 回出ます。最後の 1 行は途中で切れます | 違う文の催促が 2 回です |
| 刺すが、口に運ばない | 「Bring it to your mouth」が 6 回出ます | 違う文が 1 回ずつ、合計 2 回です |
| 口に運ぶが、決定しない | 「Wait for the apple」が最大 5 回出ます | 3 回とも違う文で、だんだん具体的になります |
| 速い | 最初の文が 1.0 秒、次が 2.8 秒で切れます | 最初の文は 1.4 秒で切れますが、次の文にもりんごが入っています |
| 違う物を生む | 毎回同じ文です | 3 回で文が変わります |
| 正しくやる | 約 15 秒で終わります | 約 16 秒で終わります。5 番目まで待つ分、少し長くなります |
| 飛ばす・やり直す・行き来する | 声が止まります。飛ばしても、三の段は「覚えた」前提で話します | りんごを生んでいなければ、三と四の段の文が変わります |

### 三の段

| 場合 | いま | 修正案 |
|---|---|---|
| 操作しない | 10 秒から 90 秒まで無言です。最後に「That's the fish」と言います | 催促が 2 回出ます。最後は「心配しないで」です |
| 速い | 最初の 5 秒に生んだ物は無視されます | 最初から受け取ります |
| 違う食感を選ぶ | 魚が出るまで「Not that one.」が続きます | 何が出ても、場所の説明に進みます |
| 村の前で正しくやる | 魚が生まれ、間違った規則を聞きます | にんじんが生まれ、「場所ごとに違う」と聞きます |
| 海の前で正しくやる | 届くと、四の段がほぼなくなります | 魚が生まれ、「海ではその食感が魚」と聞きます |
| どちらの範囲にもいない | 5 番目以外では何も生まれず、黙っています | 15 秒で `t3-which-feel` を言い直します。立つ所の案内は、未解決に書きました |
| 飛ばす・やり直す・行き来する | 四の段へ進むか、導入へ戻ります | 同じです。四の段だけでも規則を聞けます |

### 四の段

| 場合 | いま | 修正案 |
|---|---|---|
| 操作しない | 最初の 3 秒だけ話し、90 秒まで無言です。最後に「true god」と言います | 15 秒と 30 秒に催促します。最後の「true god」は言いません |
| 速い | 「Walk」が 1.0 秒で切れます | `Now, go to the sea.` は切れますが、着いてからの 2 行は最後まで出ます |
| 違う物を生む | 黙っています | 「もう少し待って」と言います |
| 違う場所・狙いが外れる | 黙るか、「Not here」が 1.0 秒で切れます | 場所なら「光る所へ」、狙いなら「惜しい」と言います |
| 正しくやる | 約 23 秒で終わります | 約 23 秒で終わります |
| 飛ばす | 締めを聞かずに障子が開きます | 同じです |

### チュートリアルから本編へ

| 場合 | いま | 修正案 |
|---|---|---|
| 最後まで進む | 障子 3.6 秒と霞 2.9 秒の間は無言です。本編は「GO!」の文字だけで始まります | 最後の「The village awaits you.」が、障子の開く合図になります |
| Y で本編へ飛ぶ | 声が止まり、霞に包まれて本編が始まります | 同じです |
| Y で本編から戻る | 導入の動画から始まります | 同じです |

## 修正案の文と、言い回しの根拠

秒数は、いまの声 24 本の長さから求めた見込みです。ずれは最大 0.5 秒でした。字幕の幅では、どれも 2 行に収まる長さにしました。

| 文 | 秒 | 合わせた既存の言い回し | 動詞の確認 |
|---|---|---|---|
| Please rise, and come to the altar. | 2.8 | 今の「Please stand up」 | `rise` は、儀式で立ってもらうときの言い方です。`altar` は、しめ縄を張った台を指します |
| Welcome, our god. I am the shrine maiden here. | 3.9 | 終わりの「Thank you, our god.」 | `am` だけです。巫女は英語で `shrine maiden` です |
| Take your fork, and pierce the glowing cloud. | 3.3 | 今の文、掛け軸の「Pierce a cloud.」 | `pierce` は、とがった物で刺すときに合います |
| It floats before you. Pierce the glowing cloud. | 3.4 | 同上 | `float` は雲に合います。`before you` は「目の前」です |
| Taste the cloud. Put it in your mouth. | 2.9 | 掛け軸の「TASTE」と「Put it in your mouth.」 | `taste` は「味わう」です。`eat` にすると、飲み込む意味になります |
| Can you feel it? The feel keeps changing. | 3.1 | 掛け軸の「The feel changes.」 | `keep changing` は、変わり続ける意味で合います |
| Press the button. The cloud will become a blessing. | 3.5 | 今の「press the button」 | `become` は、雲が恵みに変わるので合います |
| Look! A blessing, born from your mouth! | 3.6 | 今の「A blessing is born from your mouth!」 | `born` は今の文のままです |
| Now, create the apple the villagers once offered you. | 3.6 | 動画の「the villagers offered food to their god」 | `create` は掛け軸の「CREATE」と同じです |
| Be patient. The apple comes late. | 2.7 | 今の「Wait for the apple.」 | `come late` は、順番があとだと伝わります |
| Each feel brings a different blessing. Wait for the apple. | 3.9 | 今の「As the feel changes, so does the blessing.」 | `bring` は、動画の「brought forth」と同じ仲間です |
| The fifth feel is the apple. | 1.8 | 今の「Which feel was the fish?」 | `is` だけです |
| Not yet. Wait a little longer. | 2.5 | 今の「Wait for the apple.」 | `wait` は、食感が変わるのを待つ操作に合います |
| The apple! Remember this feel. | 2.5 | 今の「Remember that feel.」 | いま口にある食感なので、`that` を `this` にします |
| Try the feel of the apple again. | 2.0 | 今の「Try it again.」、掛け軸の「the apple's feel」 | 二の段で一度できているので、`again` が正しくなります |
| Pierce a cloud, and see what this place gives. | 3.3 | 今の「Pierce a cloud」「what each place needs」 | `give` は、土地が恵みを与える意味で合います |
| A different blessing! Each place has its own. | 3.3 | 今の「That too is a blessing」「each place」 | `has its own` は「それぞれにある」です |
| A fish! By the sea, that feel brings fish. | 3.7 | 今の「the people by the sea」 | `bring` を上とそろえます |
| Now, go to the sea. | 2.0 | 今の「go to the place that glows」 | 1 歩で着くこともあるので、`walk` より `go` が合います |
| Follow the footprints to the sea. | 2.0 | 掛け軸の「Walk to the sea.」 | `follow` は、足あとをたどるときの動詞です |
| Go to the place that glows. | 1.7 | 今の `t4-not-here` の後半 | 今の文のままです |
| Here, that same feel brings fish. | 2.7 | 今の「create it here」 | `bring` を上とそろえます |
| Here, wait for the fish. It comes late. | 3.6 | 今の「Wait for the apple.」 | 上の `comes late` とそろえます |
| Face the one who wants it, and create the fish. | 3.4 | 今の「They want fish.」 | `face` は「顔を向ける」です。食べ物は顔の方へ飛ぶので、正確です |
| So close! Let it fall beside the one who wants it. | 3.5 | 台本の「So close!」、今の「blessings fall」 | `fall` は落ちる動きに合います。`throw` は手で投げる意味になります |
| Go where they call, and create what they need. | 3.3 | 今の「Find what each place needs」 | `call` は「助けを求める」です。吹き出しに合います |
| Now you are a true god. The village awaits you. | 3.4 | 今の「Now you are a true god.」 | `await` は、少し古風な「待つ」です |
| Do not worry, our god. Let us go on. | 3.4 | 動画の「Do not be startled...」 | 短縮形を使わない言い方を、動画とそろえます |
| Squeeze your left hand to chew. | 1.9 | 今の「Take the fork in your hand.」 | 決定 2 が B のときだけ使います |

`Splendid!`、`Bring it to your mouth.` など、変えない文は載せていません。英語を母語にする人の確認は、まだ受けていません。

## 使った知見

本文を開いて確かめた物だけを使いました。

| 知見 | 書いてある所 | Mitama での使い方 |
|---|---|---|
| 進めない人には、声の助けをだんだん具体的にする。早い人には、話を飛ばさせる | Meta [Onboarding best practices](https://developers.meta.com/horizon/design/hands-onboarding-best-practices/) の「Allow players to set the pace for their learning」。Vacation Simulator の例 | 催促を 2 段階にし、済んだ操作の文は言いません |
| 催促は、1 回目を性格のある長めの文、2 回目以降を短く明白な文にする | Amanda Lynn Chartier さんの [Q&A](https://amandalynnchartier.substack.com/p/q-and-a-how-do-you-make-instructional) の「So what's a happy medium approach?」。個人の意見だと、本人が断っています | 1 回目は世界観に寄せ、2 回目は短くします |
| 同じ文を繰り返さない。返事がないまま聞き直すのは 2 回まで | Google [Conversation design: Errors](https://developers.google.com/assistant/conversation-design/errors) の「No Match」と「No Input」。公開が終わったサービスの資料です | 催促を 2 回で止め、あとは雲の光に任せます |
| 同じことを、見た目・音・動きで重ねて伝える | Game Developer [The Elegance of First-Time User Experience in Valve's The Lab](https://www.gamedeveloper.com/game-platforms/the-elegance-of-first-time-user-experience-in-valve-s-the-lab) の終わりの「The Lab never tells you anything once」 | 声を止めたあとも、光・足あと・掛け軸を残します |
| 3 回できると身につく | Meta [More Best Practices for New User Onboarding](https://developers.meta.com/horizon/blog/growth-insights-series-best-practices-user-onboarding-recall-progression/) の「Three Times Rule」 | 同じ食感を、二・三・四の段で 1 回ずつ使います |
| 字幕は 1 行 40 文字以内、2 行まで | Microsoft [XAG 104](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/104) の「Implementation guidelines」の Length | 修正案を、どれも 60 文字以内にしました |

使わなかった知見は次のとおりです。

- **できるまで何度でも練習させる**（Meta、上の「Three Times Rule」の節）: 展示と撮影が止まるので、90 秒の打ち切りを残します。
- **催促をどんどん長く、皮肉にする**（Chartier さんの記事の GLaDOS の例）: 体験者を神として迎える巫女に合いません。
- **字幕は 1 分に 160〜180 語**（BBC [Subtitle Guidelines](https://www.bbc.co.uk/accessibility/forproducts/guides/subtitles/)）: 画面だけを見るテレビの基準です。操作しながら読む体験では速すぎるので、いまの遅い計算を残します。
- **口や手の動きを画面の文で詳しく説明する**: 文を読むと、雲や村から目が離れます。撮影でも、文字ばかりが写ります。

催促を 10 秒と 25 秒にする根拠は、外の資料では見つかりませんでした。いまの一の段が 10 秒なので、それを出発点にした仮の値です。Inspector で変えられるようにします。

## 次の段階でする作業

決定のあと、次の順で進めます。

1. **共通の待ち方を足す**（`Assets/Scripts/Flow/`）。催促を 2 回まで言う、もう済んでいれば言わない、の 2 つです。秒数は Inspector に出します。
2. **4 つの段を直す**（`Tutorial1Fork.cs` 〜 `Tutorial4Deliver.cs`）。上の表のとおりに変えます。
3. **声の切り方を直す**（`MikoLineQueue.CutAt`）。決定 5 が A なら、残り 0.5 秒以下のときに言い切ります。
4. **噛む操作を直す**（決定 2 が A のとき）。`IFork.MouthEntered` を受けて噛み始めます。`Device/` の部品なので、本編にも効きます。
5. **`Tutorial.unity` を直す**。二の段の Wanted Texture と、新しい声の欄です。文を変えた行の古い声も外します。
6. **掛け軸の三を直す**。「Which feel is the fish?」が、案 A と合わなくなります。案は `They want fish. / Each place has / its own blessing.` です。
7. **自動操作で確かめる**。この文書の「場合ごとに起きること」を、そのまま確認の一覧に使えます。

二の段で割り当てる食感は 2 つになります。いまの `wantedTexture` は 1 つしか入らないので、欄を増やす必要があります。

### 範囲外にした物

直す必要はありますが、この表では扱いません。

- **本編の始まりのひと言**: 台本には「The village still suffers. Help them all!」がありますが、コードにありません。巫女が本編で話すかどうかは、#392 と一緒に決める物です。
- **終わりのセリフ 3 つ**: `Ending.cs` にあります。HMD を外す案内は #391 で扱います。
- **字幕の見た目**: #390 で扱います。
- **導入の動画の字幕**: 「super time in the village(temporally)」や「... 1」「... 2」という、作りかけの文が残っています。応募動画に写る前に直す必要があります。

## 自分で粗を探した結果

表を作ったあとに、間違いと手抜きを探しました。

### 見つけて直した所

| 攻撃した所 | 見つかった問題 | 直し方 |
|---|---|---|
| 四の段の `t4-walk` | 最初の案は「Go to the sea. There, the same feel brings fish.」でした。計算すると、速い人では 1 秒で切れ、大事な規則が消えます | 規則を、着いたあとの `t4-here` に移しました |
| 四の段の `t4-miss` | 貝が外れて落ちたときも「So close!」と言っていました | 最後に生まれた物が魚のときだけにしました |
| 一の段の `t1-greet` | 最初は導入に置いていました。動画を飛ばすと、名乗りも消えます | 一の段の最初に移しました |
| 三・四の段の「that feel」 | 二の段を飛ばした人は、りんごの食感を知りません | りんごを生んでいない人の文を、別に用意しました |
| 三の段の案 A | 頼まれて試しただけの人の前で、村人が倒れることがあります | この段だけ、失敗の見せ方を `None` にします |
| `t2-wrong` の「Wait a little longer」 | 目当てが 2 番目のままだと、行き過ぎた人には間違いです | 目当てを最後の 2 つにしたので、必ず正しくなりました |
| `t1-button-1` | 「フォークのボタン」と書いていました。ボタンの場所は未定で、いまは左手のつまみか A ボタンです | 場所を言わない文にしました |
| #357 の表 | 写すだけでは、`t3-already-delivered` と、声がもうあることが抜けていました | コードと声のファイルから作り直しました |

### 直せずに残った所

- **「The fifth feel」は、食感の数が変わると直す必要があります。** 食感は仮の 6 つで、#54 で決まります。同じ理由で「comes late」も変わります。
- **体験者が 5 番目を数えられるかは未確認です。** 1.5 秒ごとの変化を、実機で感じ分けられるかによります。
- **村と海の範囲のすき間に立つと、何も生まれません。** すき間は約 9 cm です。セリフより、範囲を広げて直すほうが確実です。シーンの変更なので、次の段階で決めます。
- **三の段で、初めから海の範囲にいる人は、にんじんを見ません。** 違いは言葉だけで伝わります。
- **右手を握ると「口に入れた」と判定するコードがあります**（`ForkTip.cs:54, 92`）。手の追跡で遊ぶと、フォークを握っただけで先へ進む可能性があります。Quest では未確認です。
- **りんごの見本は、台の中に隠れている可能性があります。** `t2-remember` は見本を指さない文にしたので、見えなくても通じます。

### 確かめ方と、未確認のこと

- 文と条件は、`Assets/Scripts/Flow/`、`Miko/`、`Fork/`、`Device/`、`Food/`、`Village/` を読んで確かめました。
- Inspector の値は、コミット済みの `Tutorial.unity` と `Main.unity` から読みました。
- 秒数は、待ち方を写した計算です。Unity の Play では測っていません。
- 声は、長さだけを確かめました。中身を耳では聞いていません。
- Quest、実機のデバイス、撮影の見え方は未確認です。
