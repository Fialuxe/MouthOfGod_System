<img width="1671" height="941" alt="食感で、世界をつくるコンセプトボード" src="https://github.com/user-attachments/assets/dd8857cd-f279-44bb-80bf-cc0e1a6fb04f" />

# MouthOfGod_System


上の画像は、AI で作った仮のコンセプト画です。実際の画面とは違います。


> 触感デバイスが口の中に食感を伝えます。プレイヤーはその食感から食べ物・生物を特定します。その食べ物・生物を生み出して、世界（ミニチュアの村）を再構築するゲームです。

IVRC に出展した作品を、GDC 向けに再構成するプロジェクトです。IVRC 版との最大の違いは 2 つです。1 つは **「ゲームとして成立させること（ゲーム性・チュートリアル設計）」** です。もう 1 つは **神様コンセプトの前面化** です。

# 開発
- Unity: **6000.0.73f1**
- 共同編集: Scene Fusion
# どうやって開発するか
- 開発の進め方: [CONTRIBUTING.md](./CONTRIBUTING.md)
- 設計方針と避けること: [docs/architecture.md](./docs/architecture.md)
- スクリプトのリファレンス（設計の理由・つながりの図・やりたいこと別の手順・全部の型）: [docs/api/README.md](./docs/api/README.md)
- 決めたことと、採用しなかった案: [docs/decisions.md](./docs/decisions.md)
- 見た目の方針と、何にどの素材を使うか: [docs/visual-direction.md](./docs/visual-direction.md)
- 体験の台本（仮。場面ごとの語り・画面・進む条件）: [docs/scenario-book.md](./docs/scenario-book.md)
- やることと進み具合: 下の「[プロジェクト管理](#プロジェクト管理)」

## 現在の状況（2026-12-29）

導入の動画から終わりの掛け軸まで、ひと続きで遊べます。**最新の版は `develop` ブランチにあります。** `main` はそれより少し前の版です。

| できていること | 残っていること |
|---|---|
| 導入の動画、チュートリアル 1〜4、本編 2 分、終わりの場面 | Quest をかぶって、最初から最後まで通して確かめる（[#361](https://github.com/Fialuxe/MouthOfGod_System/issues/361)） |
| 触感デバイス（Arduino）との接続と、デバイスなしで試すための Mock | AprilTag を置いたときの、ミニチュアの高さのずれを直す（[#405](https://github.com/Fialuxe/MouthOfGod_System/issues/405)） |
| 山・海・草原・村の 4 つのフィールドと、村人の反応 | 食感と場所の関係が、体験者に伝わるかを確かめる（[#404](https://github.com/Fialuxe/MouthOfGod_System/issues/404)） |
| 巫女のセリフと声 | 雲が体験者の視界をふさがないようにする（[#393](https://github.com/Fialuxe/MouthOfGod_System/issues/393)） |

## プロジェクト管理

やることは [Issue](https://github.com/Fialuxe/MouthOfGod_System/issues) に書きます。

1. open の Issue から、やるものを選びます。
2. 何日かかけて進めるなら、Assignee に自分を入れます。2 人が同じものを始めないようにするためです。
3. PR でマージし、終わった Issue を閉じます。

ラベルと担当の扱いは [docs/issue-workflow.md](docs/issue-workflow.md) にあります。

---

## 1. コンセプト：あなたは神様
<img width="888" height="507" alt="image" src="https://github.com/user-attachments/assets/2de52110-8915-4ed4-b515-ca72c7abd2cd" />

プレイヤーは、村で信仰されている神様です。

1. 神様は村から奉納された食べ物（お供え物）を食べて暮らしています。
2. その食感を覚えています。
3. ある日、村の食べ物が足りなくなります。山の木にリンゴがならず、海に魚が現れなくなります。
4. 神様は雲や霞を食べます。そして、**お供え物と同じ食感のものを口から生み出して**、村を助けます。

> 「なぜこの操作をするのか」「なぜこの目的を達成したいのか」を、世界観が説明します。これが神様コンセプトの役割です。

## 2. ゲームの骨子

| 項目 | 内容 |
|---|---|
| 目的 | 適切な食べ物を、適切な場所に届ける |
| 操作 | フォーク型のデバイスで雲を刺す。先を口に含んで噛みます。食感は時間で変化します。狙った食感になった瞬間に決定すると、それが生み出されます |
| チャレンジ | 口の中の感覚だけで「今のは牛だ」と見分ける |
| 成功 | 適切な食べ物を適切な場所に届けられた |
| 失敗 | 頼まれていない食べ物を、困っている村人の近くに落とす。いちばん近い村人が倒れます |
| スコア（仮） | 届けるたびに点が入る。続けて届けると倍率が上がる |
| 手応え | 自分が生み出したもので村が豊かになっていく |

### 体験のイメージ
- 目の前に、山・海・草原・村のフィールドを持つミニチュアの村があります。
- 最初にチュートリアルで、フォークの使い方と「食感と食べ物の対応」を覚えます。
- フォーク型のデバイスで、周りに浮かぶ雲（霞）を刺します。その一部を口に含んで噛むと、食感が時間ごとに切り替わります。
- 出せるのは、はっきりした食べ物の食感（リンゴの食感など）ではありません。**見分けられる数種類の食感**を出します。いまは 6 種類です（仮）。何が生まれるかは、食感と、体験者が立っている場所で決まります。
- 欲しい食感の瞬間にボタンで決定します。すると、その食べ物・生物が口から生み出されます。
- それを、欲しがっている村人の近くへ飛ばします。たとえば、野菜は村へ、魚は海へ届けます。
- プレイヤーはミニチュアの周りを歩いて、場所を選びます。

### IVRC 版からの変更点
| | IVRC | GDC |
|---|---|---|
| 復元される対象 | 食品だけ | 食品だけでなくてもよい（牛・魚などの生物も） |
| コンセプト | 神様コンセプトは裏設定 | **神様コンセプトを前面に** |
| ユーザーの移動 | 移動しない | 移動してもらう（見栄えのため） |

## 3. 体験フロー

**体験はすべて英語で行います**。語り・画面の文・スタッフの説明も英語にします。この節は日本語の下書きです。英語の文は [シナリオブック](docs/scenario-book.md)（仮）にあります。

1 人あたり約 8 分かかります（Quest をつけている間は約 6 分）。数字はすべて仮で、試遊しながら変えます。もとの案と経緯は [#38 のコメント](https://github.com/Fialuxe/MouthOfGod_System/issues/38#issuecomment-6083490067) にあります。

```mermaid
flowchart LR
  W[待機画面] -->|Quest をかぶると自動で| P[プロローグ]
  P --> S[台の前へ<br/>スタッフが案内]
  S --> T[チュートリアル 1〜4]
  T --> M[本編 2 分]
  M --> E[エンディング]
  E --> R[外す・消毒<br/>次の人]
  R -->|自動で戻る| W
```

| 場面 | 時間（仮） | どこで |
|---|---|---|
| 受付・説明・Quest とデバイスをつける | 1 分 | ブース（スタッフ） |
| プロローグ | 45 秒 | 座っても立ってもよい |
| 台の前へ | 15 秒 | スタッフが案内 |
| チュートリアル 1〜4 | 2 分 30 秒 | 台の前 |
| 本編 | 2 分 | 台の周り |
| エンディング | 30 秒 | 台の前 |
| 外す・消毒・次の人の準備 | 1 分 | ブース（スタッフ） |

GDC には 1 人あたりの時間の決まりはありません。目安は、出展者の助言（デモは 10 分くらいに収める）とします。混んだときのために、本編の制限時間は設定（データ）で変えられるようにします。

チュートリアルのいまの流れとセリフは、[docs/tutorial-lines.md](docs/tutorial-lines.md) にあります。終わり方は [docs/ending-and-curtain.md](docs/ending-and-curtain.md) にあります。体験全体の台本の下書きは、[シナリオブック](docs/scenario-book.md) と [docs/experience-flow.md](docs/experience-flow.md) です。

## 4. 未解決・要確認

まだ決まっていないことは、Issue と [docs/experience-flow.md「未解決・要確認」](docs/experience-flow.md#未解決要確認) にあります。

## 5. 開発の進め方（概要）

- リポジトリ: https://github.com/Fialuxe/MouthOfGod_System
- Git のブランチ運用と Scene Fusion を使います。詳細は [CONTRIBUTING.md](./CONTRIBUTING.md) を参照してください。
- ブランチの使い分け: 機能は `feature/`、バグは `fix/`、シーン制作は `scene/`、文書は `docs/` を使います。いまは `develop` から切ります。
- 実行用の共有シーンは 2 つです。本編は `Assets/Scenes/Main.unity`、チュートリアルは `Assets/Scenes/Tutorial.unity` です。通しで試すときは `Tutorial.unity` から Play します（[チュートリアルの部屋](docs/tutorial-room.md)）。動作確認用シーンは `Assets/Scenes/Sandbox/` に自分専用のものを作ります。
- スクリプトの書き方と、データの置き場所（`Assets/Data/`）は、[CONTRIBUTING.md「4. スクリプト」](./CONTRIBUTING.md#4-スクリプト) にあります。
- アセットはローポリで統一すると調達しやすくなります。


## 資料

体験スペースと配置イメージ
<img width="2720" height="1840" alt="field_with_margin_and_ellipse" src="https://github.com/user-attachments/assets/c3650849-d3fd-4aa1-ad91-45972f7e8185" />

雲を食べ物に変える瞬間のイメージ
<img width="821" height="645" alt="image" src="https://github.com/user-attachments/assets/4b5259a5-8a90-42b4-8b86-b09dd2ed0fa7" />

## 6. 応募（GDC）

alt.ctrl.GDC 2027 の応募は、2026/10/31 に締め切られました。入選した作品は、2027/3/1〜5 に San Francisco で展示します。

応募フォームの項目、審査の考え方、入選後の条件は [docs/alt-ctrl-gdc-application.md](docs/alt-ctrl-gdc-application.md) にあります。
