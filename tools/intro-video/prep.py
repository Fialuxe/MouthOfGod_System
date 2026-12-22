"""素材から、奥行き・切り抜き・補完した背景を作り、layers/ に置く。素材の絵を差し替えたときだけ流す。

使い方: python prep.py <depth-anything-v2-small の model.onnx> [直す絵の番号 ...]
番号を省くと全部を作り直す。例: python prep.py model.onnx 08
"""
import sys, pathlib
import cv2, numpy as np

HERE = pathlib.Path(__file__).parent
A, L = HERE / "assets", HERE / "layers"
W = 2048

# 絵の枠（和紙の帯）を除いて使う範囲 (x0, y0, x1, y1)。元の画像の画素で測った値。
CROP = {
    "01_reference_scroll.jpg": (58, 186, 1930, 648),
    "02_reference_offering.jpg": (0, 60, 1529, 1010),
    "03_village_flourishing.jpg": (0, 70, 1672, 862),
    "04_drought_village.jpg": (0, 70, 1671, 850),
    "07_god_mouth.webp": (0, 0, 2048, 1152),
    "08_fork_cloud.webp": (0, 0, 2048, 1152),
    "09_villagers_joy.webp": (0, 78, 2048, 1062),
    "10_sea_fish.webp": (0, 0, 2048, 1152),
    "11_blessings_vanishing.webp": (0, 0, 2048, 1152),
}
# 同じ構図の、枯れた姿。元の絵と同じ位置に重ね、恵みが届いた所から元の絵へ戻す。
DRY = {"08": "08_dry_village_withered.webp", "10": "10_dry_sea_desolate.webp"}


def load(name):
    im = cv2.imread(str(A / name))
    x0, y0, x1, y1 = CROP[name]
    im = im[y0:y1, x0:x1]
    w = 3400 if name.startswith("01") else W
    return cv2.resize(im, (w, round(im.shape[0] * w / im.shape[1])), interpolation=cv2.INTER_LANCZOS4)


def depth(sess, im):
    h, w = im.shape[:2]
    s = 518 / min(h, w)
    size = (min(round(w * s / 14) * 14, 1904), round(h * s / 14) * 14)
    x = cv2.resize(im, size, interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32) / 255
    x = (x - (0.485, 0.456, 0.406)) / (0.229, 0.224, 0.225)
    d = sess.run(None, {sess.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0].squeeze()
    lo, hi = np.percentile(d, (1, 99))
    d = np.clip((d - lo) / (hi - lo), 0, 1).astype(np.float32)
    d = cv2.resize(d, (w // 2, h // 2), interpolation=cv2.INTER_CUBIC)
    # 前景の縁を少し外へ広げる。縁の線が背景側に取り残されて二重に見えるのを防ぐ。
    d = cv2.dilate(d, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    return np.clip(cv2.GaussianBlur(d, (0, 0), 2.0), 0, 1)


def cut(im, rect, fg=(), bg=(), it=6, feather=1.1, grow=0):
    """rect の中を GrabCut で切り抜く。fg / bg は、確実に内側 / 外側の多角形。"""
    m = np.full(im.shape[:2], cv2.GC_BGD, np.uint8)
    x0, y0, x1, y1 = rect
    m[y0:y1, x0:x1] = cv2.GC_PR_BGD if fg else cv2.GC_PR_FGD
    for p in fg:
        cv2.fillPoly(m, [np.array(p, np.int32)], cv2.GC_FGD)
    for p in bg:
        cv2.fillPoly(m, [np.array(p, np.int32)], cv2.GC_BGD)
    cv2.grabCut(im, m, None, np.zeros((1, 65)), np.zeros((1, 65)), it, cv2.GC_INIT_WITH_MASK)
    a = ((m == 1) | (m == 3)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(a)
    if n > 1:
        keep = [i for i in range(1, n) if st[i, 4] > 0.04 * st[1:, 4].max()]
        a = np.isin(lab, keep).astype(np.uint8)
    a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    if grow:
        a = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1,) * 2))
    return cv2.GaussianBlur(a.astype(np.float32), (0, 0), feather)


def fill(im, a, grow=9):
    """切り抜いた跡を、周りの色と紙の目で埋める。"""
    m = cv2.dilate((a > 0.02).astype(np.uint8), np.ones((grow, grow), np.uint8))
    s = 4
    sm = cv2.resize(im, None, fx=1 / s, fy=1 / s, interpolation=cv2.INTER_AREA)
    mm = cv2.resize(m, (sm.shape[1], sm.shape[0]), interpolation=cv2.INTER_NEAREST)
    mm = cv2.dilate(mm, np.ones((3, 3), np.uint8))
    f = cv2.resize(cv2.inpaint(sm, mm, 5, cv2.INPAINT_TELEA), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_CUBIC)
    g = im.astype(np.float32) - cv2.GaussianBlur(im.astype(np.float32), (0, 0), 3)
    patch = g[20:220, im.shape[1] // 2:im.shape[1] // 2 + 200]
    grain = np.tile(patch, (im.shape[0] // 200 + 1, im.shape[1] // 200 + 1, 1))[: im.shape[0], : im.shape[1]]
    k = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2)[..., None]
    return np.clip(im * (1 - k) + (f + grain * 0.7) * k, 0, 255).astype(np.uint8)


def save_cut(name, im, a, box=None):
    out = np.dstack([im, (np.clip(a, 0, 1) * 255).astype(np.uint8)])
    if box:
        x0, y0, x1, y1 = box
        out = out[y0:y1, x0:x1]
    out[out[..., 3] == 0] = 0            # 見えない所の色を消して、ファイルを小さくする
    cv2.imwrite(str(L / f"{name}.png"), out)


def pts(s, *p):
    return [(x * s, y * s) for x, y in p]


# 色をそろえる目標 (Lab の平均と標準偏差)。01 の絵巻を基準に、村の状態で明るさと彩度だけを少し変える。
MOOD = {"01": 0, "02": 0, "03": 1, "04": -1, "07": 1, "08": 1, "09": 1, "10": 1, "11": 0}


def grade(im, ref, mood, k=0.65):
    lab = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    m, s = lab.reshape(-1, 3).mean(0), lab.reshape(-1, 3).std(0)
    rm, rs = ref
    rm = rm + np.array([3.0 * mood, 0, 0])
    tm, ts = m + (rm - m) * k, s + (rs - s) * k * 0.6
    out = (lab - m) * np.clip(ts / s, 0.75, 1.3) + tm
    out[..., 1:] = tm[1:] + (out[..., 1:] - tm[1:]) * (1 + 0.12 * mood)
    return (np.clip(cv2.cvtColor(out.astype(np.float32), cv2.COLOR_LAB2BGR), 0, 1) * 255).astype(np.uint8)


# 10 の魚の範囲 (1280 幅で測った x0, y0, x1, y1)。下から上の順。跳ねる順番になる。
FISH = [(795, 400, 832, 438), (758, 356, 803, 418), (886, 362, 924, 410), (833, 324, 898, 388), (842, 266, 897, 328),
        (933, 204, 990, 268), (874, 180, 935, 238), (924, 95, 994, 158), (1034, 50, 1068, 118)]


FORK_08 = [(900, 222), (915, 222), (935, 240), (955, 249), (985, 273), (1020, 303), (1040, 320), (1062, 338), (1085, 344), (1097, 352),
           (1120, 380), (1140, 398), (1175, 425), (1215, 446), (1260, 461), (1276, 465), (1275, 469), (1255, 466), (1200, 452), (1160, 428),
           (1135, 407), (1110, 388), (1100, 384), (1096, 390), (1103, 402), (1130, 424), (1165, 446), (1210, 466), (1250, 481), (1262, 486),
           (1258, 492), (1235, 484), (1190, 470), (1150, 450), (1100, 421), (1075, 398), (1062, 378), (1055, 355), (1035, 333), (985, 298),
           (940, 268), (900, 245), (890, 240)]
INDEX_08 = [(816, 168), (936, 170), (955, 210), (969, 240), (966, 250), (955, 249), (935, 240), (925, 236), (892, 246), (860, 256), (816, 262)]
FINGERS_08 = [(820, 250), (890, 238), (932, 264), (931, 300), (929, 338), (918, 341), (900, 330), (893, 322), (880, 350), (868, 372),
              (855, 372), (845, 362), (840, 347), (828, 370), (816, 372)]
HANDLE_08 = [(515, 20), (531, 12), (672, 76), (660, 104), (544, 58)]


def main(model, only=()):
    import onnxruntime as ort
    from concurrent.futures import ThreadPoolExecutor
    L.mkdir(exist_ok=True)
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = 4
    sess = ort.InferenceSession(model, opt)
    r = cv2.cvtColor(load("01_reference_scroll.jpg").astype(np.float32) / 255, cv2.COLOR_BGR2LAB).reshape(-1, 3)
    ref = (r.mean(0), r.std(0))

    def one(name):
        n = name[:2]
        im = load(name)
        d = depth(sess, im)
        full = cv2.resize(d, (im.shape[1], im.shape[0]))
        im = grade(im, ref, MOOD[n])
        s = 1.6
        if n in DRY:
            cv2.imwrite(str(L / f"{n}_dry.jpg"), grade(cv2.imread(str(A / DRY[n])), ref, -1, .5), [cv2.IMWRITE_JPEG_QUALITY, 92])
        if n == "07":
            arm = cut(im, (750, 310, 2048, 800),
                      fg=[pts(s, (690, 240), (760, 215), (830, 262), (900, 330), (1000, 350), (1100, 430), (960, 455), (900, 390), (790, 335), (720, 275)),
                          pts(s, (590, 243), (690, 241), (690, 247), (590, 249)), pts(s, (490, 248), (560, 266), (585, 252), (590, 262), (560, 270), (520, 266))],
                      bg=[pts(s, (470, 195), (680, 195), (680, 232), (590, 238), (560, 250), (490, 238)), pts(s, (470, 275), (650, 275), (650, 500), (470, 500)),
                          pts(s, (850, 200), (1280, 200), (1280, 330), (1150, 345), (960, 318), (900, 300)), pts(s, (850, 480), (1280, 470), (1280, 500), (850, 500))])
            hh, ww = im.shape[:2]
            yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32) / s
            arm *= np.clip((1180 - xx) / 60, 0, 1)
            puff = np.exp(-(((xx - 532) / 52) ** 2 + ((yy - 215) / 34) ** 2) ** 1.6)
            save_cut("07_arm", im, arm)
            save_cut("07_puff", im, puff)
            im = fill(im, np.maximum(arm, (puff > 0.12).astype(np.float32)), 13)
            d = np.where(cv2.resize(arm, d.shape[::-1]) > 0.02, cv2.erode(d, np.ones((151, 151))), d)
        elif n == "08":
            arm = cut(im, (0, 0, 1290, 900),
                      fg=[pts(s, (330, 15), (560, 120), (690, 225), (790, 293), (690, 245), (540, 160), (560, 200), (500, 190), (300, 240), (230, 280), (60, 480), (10, 480), (10, 60), (270, 160), (400, 70))],
                      bg=[pts(s, (610, 100), (800, 100), (800, 270), (700, 222), (620, 160)), pts(s, (300, 290), (640, 250), (700, 290), (780, 310), (780, 560), (180, 560), (290, 400)),
                          pts(s, (100, 0), (310, 0), (320, 60), (240, 130), (120, 120)),
                          [(700, 322), (716, 306), (770, 296), (806, 322)], [(440, 236), (520, 182), (512, 168), (430, 222)]])
            # 指より先は、輪郭を測った多角形で切る。GrabCut では細い歯が落ち、周りの紙が付くため。
            tip = np.zeros(im.shape[:2], np.float32)
            for p in (FORK_08, INDEX_08, FINGERS_08, HANDLE_08):
                cv2.fillPoly(tip, [np.array(p, np.int32)], 1.0, cv2.LINE_AA)
            arm[170:, 826:] = 0
            arm = np.maximum(arm, cv2.GaussianBlur(tip, (0, 0), 0.7))
            save_cut("08_arm", im, arm)
            im = fill(im, arm, 13)
            d = np.where(cv2.resize(arm, d.shape[::-1]) > 0.02, cv2.erode(d, np.ones((201, 201))), d)
            # 雲は、村が枯れていても見せる。枯れた絵との明るさの差から範囲を取る。
            yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]].astype(np.float32) / im.shape[1]
            near = np.clip(2.2 - 2 * np.hypot((xx - .605) / .125, (yy - .222) / .068), 0, 1)
            cv2.imwrite(str(L / "08_keep.png"), cv2.resize((cv2.GaussianBlur(near, (0, 0), 6) * 255).astype(np.uint8), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA))
        elif n == "02":      # 村へ飛ぶりんご。手前の 1 つは、全体が見えている
            x0, y0, x1, y1 = 1178, 878, 1330, 1006
            big = cv2.resize(im[y0:y1, x0:x1], None, fx=3, fy=3.4, interpolation=cv2.INTER_LANCZOS4)      # 皿に隠れた分だけ縦を伸ばす
            m = np.zeros(big.shape[:2], np.float32)
            cv2.ellipse(m, (228, 236), (199, 166), 0, 0, 360, 1, -1, cv2.LINE_AA)
            cv2.polylines(m, [np.array([(279, 40), (270, 62), (275, 98)], np.int32)], False, 1, 11, cv2.LINE_AA)
            hsv = cv2.cvtColor(big, cv2.COLOR_BGR2HSV).astype(np.float32)
            red = (np.minimum(hsv[..., 0], 180 - hsv[..., 0]) < 14) & (hsv[..., 1] > 75)
            red = cv2.morphologyEx(red.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8))
            red[:110] = 1
            hsv[..., 1] = np.clip(hsv[..., 1] * 1.3, 0, 255)
            save_cut("02_apple", cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR), cv2.GaussianBlur(m * red, (0, 0), 2.5))
        elif n == "11":      # 牛と鶏が消えた後の絵。跡には、近くの地面を写す。粒になって消える動きに使う
            dry = im.copy()
            for (cx, cy), (rx, ry), (sx, sy) in (((962, 722), (134, 94), (1000, 905)), ((560, 964), (116, 98), (330, 1040))):
                src = im[sy - ry:sy + ry, sx - rx:sx + rx]
                m = np.zeros(src.shape[:2], np.uint8)
                cv2.ellipse(m, (rx, ry), (rx - 4, ry - 4), 0, 0, 360, 255, -1)
                dry = cv2.seamlessClone(src, dry, m, (cx, cy), cv2.NORMAL_CLONE)
            cv2.imwrite(str(L / "11_dry.jpg"), grade(dry, ref, -1, .3), [cv2.IMWRITE_JPEG_QUALITY, 92])
        elif n == "10":
            tot = np.zeros(im.shape[:2], np.float32)
            for i, b in enumerate(FISH):
                x0, y0, x1, y1 = (round(v * s) for v in b)
                seed = (full > cv2.GaussianBlur(full, (0, 0), 40) + 0.03).astype(np.uint8)
                m = np.full(im.shape[:2], cv2.GC_BGD, np.uint8)
                m[y0:y1, x0:x1] = cv2.GC_PR_BGD
                m[y0:y1, x0:x1][seed[y0:y1, x0:x1] > 0] = cv2.GC_PR_FGD
                cv2.ellipse(m, ((x0 + x1) // 2, (y0 + y1) // 2), (5, 5), 0, 0, 360, cv2.GC_FGD, -1)
                cv2.grabCut(im, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
                a = ((m == 1) | (m == 3)).astype(np.uint8)
                _, lab, st, _ = cv2.connectedComponentsWithStats(a)
                a = cv2.GaussianBlur((lab == 1 + st[1:, 4].argmax()).astype(np.float32), (0, 0), 1.0)
                save_cut(f"10_fish{i}", im, a, (x0 - 6, y0 - 6, x1 + 6, y1 + 6))
                tot = np.maximum(tot, a)
            im = fill(im, tot, 9)
            d = np.where(cv2.resize(tot, d.shape[::-1]) > 0.01, cv2.erode(d, np.ones((61, 61))), d)
        elif n == "01":      # 村の前で生まれる作物。元の絵で 35 画素ほどなので、4 倍に拡大してから切る
            src = cv2.imread(str(A / name))
            for (x0, y0, x1, y1), c, rad, bad in (((1200, 548, 1248, 592), (1225, 571), (15, 13), [(1200, 578), (1208, 578), (1214, 592), (1200, 592)]),):
                big = cv2.resize(src[y0:y1, x0:x1], None, fx=6, fy=6, interpolation=cv2.INTER_LANCZOS4)
                m = np.full(big.shape[:2], cv2.GC_PR_BGD, np.uint8)
                m[:6], m[-6:], m[:, :6], m[:, -6:] = 0, 0, 0, 0
                e = ((c[0] - x0) * 6, (c[1] - y0) * 6)
                cv2.ellipse(m, e, (round(rad[0] * 7.6), round(rad[1] * 7.8)), 0, 0, 360, cv2.GC_PR_FGD, -1)
                cv2.ellipse(m, e, (rad[0] * 5, rad[1] * 5), 0, 0, 360, cv2.GC_FGD, -1)
                cv2.fillPoly(m, [np.array([((x - x0) * 6, (y - y0) * 6) for x, y in bad], np.int32)], cv2.GC_BGD)
                cv2.grabCut(big, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
                a = cv2.morphologyEx(((m == 1) | (m == 3)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
                sharp = np.clip(big.astype(np.float32) * 1.9 - cv2.GaussianBlur(big, (0, 0), 5).astype(np.float32) * .9, 0, 255).astype(np.uint8)
                hsv = cv2.cvtColor(sharp, cv2.COLOR_BGR2HSV).astype(np.float32)
                # 村の緑に埋もれないように濃くする。緑のかぼちゃからは、色違いの橙も作る。(色相のずらし, 彩度, 明るさ)
                for nm2, dh, ks, kv in (("green", 12, 1.1, .78), ("orange", -7, 1.45, 1.05)):
                    v = np.dstack([(hsv[..., 0] + dh) % 180, np.clip(hsv[..., 1] * ks, 0, 255), np.clip(hsv[..., 2] * kv, 0, 255)]).astype(np.uint8)
                    save_cut(f"01_{nm2}", cv2.cvtColor(v, cv2.COLOR_HSV2BGR), cv2.GaussianBlur(a.astype(np.float32), (0, 0), 2))
        cv2.imwrite(str(L / f"{n}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 92])
        cv2.imwrite(str(L / f"{n}_d.png"), (np.clip(d, 0, 1) * 255).astype(np.uint8))
        print(n, "ok", flush=True)

    with ThreadPoolExecutor(3) as ex:
        list(ex.map(one, [n for n in CROP if not only or n[:2] in only]))
    # 巻物の軸 (01 の右端)
    im = cv2.imread(str(A / "01_reference_scroll.jpg"))[128:698, 1922:1983]
    im = cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
    a = np.zeros(im.shape[:2], np.float32)
    h, w = a.shape
    cv2.rectangle(a, (16, 78), (w - 4, h - 90), 1, -1)
    cv2.rectangle(a, (22, 14), (w - 14, h - 14), 1, -1)
    save_cut("roller", im, cv2.GaussianBlur(a, (0, 0), 1.2))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
