"""撮影表を書き出します。使い方: python doc.py <印刷用 PDF の出力先>。SHOTS.md と img/ も作り直します。"""
import html, os, subprocess, sys
import plan, boards, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); S = plan.T.SPB; os.makedirs(HERE + "/img", exist_ok=True)
AT = dict(L01=.8, L03=.6, L04=.33, L06=.5, L08=.2, L12=.7, L13=.8, L25=.5, L27=.42, L07=.45)
when, dur = {}, {}
for c in plan.CUTS:
    if c[2] in plan.SHOTS: when.setdefault(c[2], []).append(c[0] * S); dur[c[2]] = dur.get(c[2], 0) + (c[1] - c[0]) * S
for k in plan.SHOTS:
    c = next(c for c in plan.CUTS if c[2] == k); u = AT.get(k, .75); Image.fromarray((np.clip(boards.render(k, u * (c[1] - c[0]) * S, u), 0, 1) * 255).astype("uint8")).resize((480, 270), Image.LANCZOS).save(f"{HERE}/img/{k}.jpg", quality=86)
total = plan.T.TOTAL / plan.T.FPS; live = sum(dur.values()); must = [k for k, v in plan.SHOTS.items() if v[4] == "必須"]
B = []  # ("h2", 文) ("p", 文) ("ul", [文]) ("table", 見出し, 行) ("shots", 組)
h = lambda t: B.append(("h2", t)); p = lambda t: B.append(("p", t)); ul = lambda *t: B.append(("ul", t)); tb = lambda head, *r: B.append(("table", head, r))
p(f"A MAZE. 用の動画は、約 {total:.0f} 秒です。そのうち約 {live:.0f} 秒を実写で撮ります。撮るカットは {len(plan.SHOTS)} 個で、必須は {len(must)} 個です。残りは、1 本目の動画で作ったゲーム画面と題を使います。")
h("1 本の芯")
p("口から出した食べ物で、もう一度みんなを食べさせる話です。")
p("日本書紀に、口から米と魚と獣を出してもてなす食べ物の神が出てきます。客の神は「口から出した物は汚い」と怒り、その神を殺します。体験者は、殺された神の役になります。最後は、出演した全員が同じ食卓で本物のおにぎりを食べます。")
p("この話を芯にする理由は 2 つあります。1 つは、陸・海・山へ顔を向けて食べ物を出す流れが、このゲームの遊び方と同じだからです。もう 1 つは、知らない物を口に入れるためらいが、この作品にしかない体験だからです。動画は、そのためらいを隠さずに見せます。")
h("流れ")
rows = [("0〜7", "Quest をかぶった人が、説明なしに口を開きます", "この人は何を待っているのか、と思わせます"), ("7〜23", "神話を、本物の米・魚・影絵・お膳・ろうそくで語ります", "静かで美しい時間を作ります"), ("21〜23", "黒い画面に「You are her.」と出ます", "見る人を神の役にします"), ("23〜40", "フォークを清め、Quest をかぶせ、口に入れます。先端が膨らみます", "実機の仕組みを、儀式として見せます"), ("40〜69", "抜いた瞬間に曲が始まり、ゲームと実写が交互に続きます。間違える所も見せます", "遊びの楽しさを一気に見せます"), ("69〜81", "Quest を外した顔と、本物の食卓です", "この作品が人に残す物を見せます"), ("83〜96", "題です", "名前を覚えてもらいます"), ("96〜99", "フォークをくわえたまま話そうとして、笑います", "最後に緊張をほどきます")]
rows[1] = ("3〜21", rows[1][1], rows[1][2]); rows[0] = ("0〜3", rows[0][1], rows[0][2]); rows[5] = ("70〜81", rows[5][1], rows[5][2])
tb(["秒", "見せる物", "ねらい"], *rows)
h("カット")
p("撮る順番は、動画の順番ではなく、光と場所が同じ組ごとにまとめます。1 カットは、使う長さの 3 倍以上を回します。同じ枠で撮るカットは、三脚の位置を床にテープで残します。")
GR = {"A 顔": "黒い布の前で、人の顔を撮ります。1 灯だけで足ります。服は、無地の白か黒にそろえます。", "B 物": "黒い布と障子の前で、物を撮ります。人は手だけが映ります。", "C 実機": "フォーク型の実機を撮ります。絵の実機は想像で描いた形なので、実物に合わせて枠を直します。", "D 台": "暗くした広い部屋で、台と体験者を撮ります。", "E 食卓": "最後に撮ります。L06 のお膳を片づけずに使います。"}
for g, d in GR.items(): B.append(("h3", f"{g[0]} 組: {g[2:]}")); p(d); B.append(("shots", g))
h("撮れる日が 1 日しかないとき")
p("次の 8 個を優先します。これだけあれば、話が通じます。")
ul(*[f"{k} {plan.SHOTS[k][0]}: {w}" for k, w in (("L01", "始まりの引きになります"), ("L02", "神話の語りを、この口だけで支えられます"), ("L12", "口に入れる物だと伝わります"), ("L13", "膨らむ仕組みが伝わります"), ("L17", "ゲームへの切り替わりになります"), ("L20", "展示の形が伝わります"), ("L23", "いろいろな人が遊べると伝わります"), ("L26", "話の結末になります"))])
h("音")
p("曲は、口から出る音を軸にしました。いまの音は合成した仮の物です。撮影の日に、静かな部屋で次の音を録って差し替えます。")
ul("息を吸う音と吐く音です。1 人ずつ、マイクから 10 cm で録ります。", "舌打ち、唇をはじく音、歯を合わせる音です。各 20 回録ります。拍に合わせなくて構いません。", "「あ」「う」「お」と伸ばす声です。1 人 10 秒ずつ、同じ高さで録ります。", "L07 の箸の音、L03 の米の音、L27 のかじる音です。", "L22 と L28 の笑い声です。演技ではなく、本当に笑った所を使います。")
h("用意する物")
ul("カメラ: 24 コマで撮れる物を使います。L03・L04 は 120 コマ、L17 は 60 コマで撮ります。スマートフォンでも構いません。", "光: 向きを決められるライト 1 灯、電球 1 個、光を柔らかくする白い布です。", "背景: 黒い布 2 枚、白い布 1 枚、障子か、木枠に貼った障子紙です。", "食べ物: 米、魚 1 匹、おにぎり 10 個以上、お膳に入れる料理です。撮った食べ物は食べます。床に落ちた物や、照明の下に長く置いた物は食べません。", "食器: 赤と黒の器です。40 個以上あると L06 の枠が埋まります。足りないときは、同じ器を動かして 2 回撮り、つなぎます。", "実機: フォーク、替えのカバー、動かすための PC です。")
h("守ること")
ul("実機を口に入れる人ごとに、カバーを替えて消毒します。L23 も同じです。", "口に入れるカットは、電源と水漏れを確かめてから撮ります。心配が残るときは、動かない先端で撮ります。", "出演者は全員 18 歳以上にし、顔を公開してよいか書面で確かめます。", "食べ物のアレルギーを、E 組の前に聞きます。", "L19 は脚立の上のカメラを、落ちないようにひもで留めます。人が真下に入らない位置に置きます。", "L08 は、布から離れた所で火を使い、水を横に置きます。")
h("日程の案")
p("検索で確かめた締切は 2027 年 1 月 10 日です。時刻と時間帯は未確認なので、1 月 8 日の提出を目指します。")
tb(["日", "すること"], ("12/23〜26", "動く絵コンテを全員で見て、下の「決めること」を決めます"), ("12/27〜28", "A 組・C 組を撮ります。口の音も録ります"), ("1/3〜4", "B 組・D 組・E 組を撮ります"), ("1/5〜6", "絵コンテの絵を、撮った映像に差し替えます"), ("1/7", "作品を知らない 3 人に見せて、何をする作品かを言ってもらいます"), ("1/8", "提出します"))
h("決めること")
ul("神話を芯にしてよいかを決めます。リポジトリでは、食べ物が口から出る演出の参考として、この神話を挙げています。作品の元にした話だと言ってよいかは、チームの判断が要ります。", "「He kills her.」という文を使うかを決めます。強すぎるときは、文を消して、ろうそくの火だけで見せます。", "題の下の「A VR ritual for one mouth.」は仮の文です。", "撮影の場所と、映る人を決めます。L26 には 6 人ほど要ります。")
h("確かめられていないこと")
p("A MAZE. の公式ページは、作業した環境の通信の制限で開けませんでした。動画の長さや形式の決まり、実機が要る作品の審査の方法は未確認です。応募の前に、公式の応募ページで確かめてください。")
tb(["分かったこと", "元"], ("締切は 2027 年 1 月 10 日、通常の応募料は 50 ユーロです。お金に余裕がない人向けの安い枠もあります", "https://2027.award.amaze-berlin.de/ （検索結果の抜粋）"), ("展示作品や、特別な操作装置の作品も応募できます。学生の作品かどうかの条件は未確認です", "https://www.killscreen.com/a-maze-announces-its-2027-awards-call-for-arthouse-games/ （検索結果の抜粋）"), ("2026 年は、儀式を扱う参加型の VR 作品 OTHERWORLDS が受賞しました", "https://www.killscreen.com/otherworlds-won-a-mazes-human-human-machine-award/ （検索結果の抜粋）"), ("口から米・魚・獣を出す神の話は、日本書紀の別伝にあります", "https://en.wikipedia.org/wiki/Ukemochi （検索結果の抜粋）と docs/food-launch.md"))
h("撮った後")
p("撮った映像が届いたら、絵コンテの同じ番号の所に入れます。長さと音は決まっているので、差し替えるだけで形になります。")

sec = lambda k: "・".join(f"{int(t // 60)}:{t % 60:04.1f}" for t in when[k][:1]) + (f"（ほか {len(when[k]) - 1} 回）" if len(when[k]) > 1 else ""); rowf = lambda k: (k, plan.SHOTS[k], sec(k), f"{dur[k]:.1f}")
md = ["# A MAZE. 用の動画の撮影表", "", "この文書は `doc.py` が `plan.py` から作ります。直すときは、`plan.py` か `doc.py` を直してください。", ""]
for b in B:
    if b[0] in ("h2", "h3"): md += ["#" * int(b[0][1]) + " " + b[1], ""]
    elif b[0] == "p": md += [b[1], ""]
    elif b[0] == "ul": md += ["- " + t for t in b[1]] + [""]
    elif b[0] == "table": md += ["| " + " | ".join(b[1]) + " |", "|" + "---|" * len(b[1])] + ["| " + " | ".join(r) + " |" for r in b[2]] + [""]
    else:
        md += ["| 絵 | カット | 撮る物 | カメラと光 | 出る所と長さ |", "|---|---|---|---|---|"]
        for k, v in plan.SHOTS.items():
            if v[5] == b[1]: _, _, s, d = rowf(k); md.append(f"| <img src=\"img/{k}.jpg\" width=\"260\"> | **{k} {v[0]}**<br>{v[4]} | {v[1]} | {v[2]}<br>{v[3]} | {s}<br>{d} 秒 |")
        md.append("")
open(HERE + "/SHOTS.md", "w").write("\n".join(md).rstrip() + "\n")
E = html.escape; H = ["<!doctype html><meta charset=utf-8><style>@font-face{font-family:M;src:url(file://%s/ShipporiMinchoB1-Bold.ttf)}@page{size:A4;margin:14mm 13mm}body{font:10.2pt/1.75 'Noto Sans CJK JP','IPAPGothic',M,sans-serif;color:#1b121a}h1{font:26pt/1.3 M;margin:0 0 4mm;color:#e0341e}h2{font:15pt/1.4 M;margin:8mm 0 2mm;border-bottom:1.5px solid #e0341e;break-after:avoid}h3{font:12.5pt/1.4 M;margin:6mm 0 1mm;break-after:avoid}p{margin:0 0 2.5mm}ul{margin:0 0 3mm;padding-left:5mm}tr{break-inside:avoid}th:first-child,td:first-child{white-space:nowrap}table.w td:first-child{white-space:normal}table{break-inside:avoid;border-collapse:collapse;width:100%%;margin:0 0 4mm}td,th{border-bottom:.6px solid #cbbfb0;padding:1.6mm 2mm;text-align:left;vertical-align:top;word-break:break-word}th{font-weight:600;background:#f7efe2}.s{display:grid;grid-template-columns:70mm 1fr;gap:5mm;break-inside:avoid;margin:0 0 4mm;padding-bottom:3.5mm;border-bottom:.6px solid #cbbfb0}.s img{width:70mm;display:block}.s b{font:12.5pt M}.o{color:#e0341e;font-weight:600}.s div p{margin:.6mm 0}.box{float:right;font-size:9pt}</style><h1>MOUTH OF GOD<br>A MAZE. 用の動画の撮影表</h1>" % os.environ.get("TEASER_FONTS", HERE + "/../fonts")]
for b in B:
    if b[0] in ("h2", "h3"): H.append(f"<{b[0]}>{E(b[1])}</{b[0]}>")
    elif b[0] == "p": H.append(f"<p>{E(b[1])}</p>")
    elif b[0] == "ul": H.append("<ul>" + "".join(f"<li>{E(t)}</li>" for t in b[1]) + "</ul>")
    elif b[0] == "table": H.append(f"<table class={'w' if len(b[2][0][0]) > 14 else 'n'}><tr>" + "".join(f"<th>{E(t)}</th>" for t in b[1]) + "</tr>" + "".join("<tr>" + "".join(f"<td>{E(t)}</td>" for t in r) + "</tr>" for r in b[2]) + "</table>")
    else:
        for k, v in plan.SHOTS.items():
            if v[5] == b[1]: _, _, s, d = rowf(k); H.append(f"<div class=s><img src='file://{HERE}/img/{k}.jpg'><div><span class=box>□ 撮った</span><b>{k} {E(v[0])}</b>　<span class=o>{v[4]}</span><p>{E(v[1])}。</p><p>カメラ: {E(v[2])}。</p><p>光: {E(v[3])}。</p><p>出る所: {s}。長さ: 合わせて {d} 秒。</p></div></div>".replace("。。", "。"))
out = sys.argv[1]; t = out + ".html"; open(t, "w").write("\n".join(H)); subprocess.run(["/opt/pw-browsers/chromium", "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={out}", "file://" + os.path.abspath(t)], check=True, stderr=subprocess.DEVNULL); os.remove(t)
