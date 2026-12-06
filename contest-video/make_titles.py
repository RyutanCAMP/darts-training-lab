# DARTS TRAINING LAB 応募動画 冒頭タイトル 2案（A=リリース / B=着弾）
# 絵・文字・効果音はすべてこのスクリプトで生成（外部素材なし）。書体は Noto Sans / Noto Sans JP（OFL）。
# 再レンダリング: python -X utf8 make_titles.py   → out/ に MP4 と確認用画像
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

W, H, FPS, DUR = 1920, 1080, 30, 4.5
NF = int(round(FPS * DUR))
SR = 48000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

LIME = (220, 246, 137)          # アプリの --accent #dcf689（一打の瞬間だけに使う）
TEXT = (241, 245, 233)          # アプリの --text
SUB = (176, 170, 222)           # 青紫寄りの副題色
FONT_EN = "C:/Windows/Fonts/NotoSans-Bold.ttf"
FONT_JP = "C:/Windows/Fonts/NotoSansJP-Bold.ttf"


# ---------- 共通 ----------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def ease_out(u, p=3):
    u = clamp(u); return 1 - (1 - u) ** p

def ease_io(u):
    u = clamp(u); return u * u * (3 - 2 * u)

def lerp(a, b, u):
    return a + (b - a) * u

def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W * 0.5) / (W * 0.62)) ** 2 + ((yy - H * 0.46) / (H * 0.75)) ** 2)
    k = np.clip(1 - d, 0, 1) ** 1.6
    edge = np.array([4, 3, 10], np.float32)
    mid = np.array([30, 22, 74], np.float32)   # 青紫
    img = edge + (mid - edge) * k[..., None]
    return Image.fromarray(img.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")

BG = make_bg()

def tracked(draw, xy, text, font, fill, track):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill, anchor="ls")
        x += font.getlength(ch) + track
    return x

def text_width(text, font, track):
    return sum(font.getlength(c) for c in text) + track * (len(text) - 1)

def make_title():
    """タイトル本体（DARTS / TRAINING LAB）と副題を別レイヤーで返す。座標は画面基準。"""
    f1 = ImageFont.truetype(FONT_EN, 250)
    t1 = 26
    w1 = text_width("DARTS", f1, t1)
    f2 = ImageFont.truetype(FONT_EN, 104)
    base2 = text_width("TRAINING LAB", f2, 0)
    t2 = (w1 - base2) / 11
    f3 = ImageFont.truetype(FONT_JP, 46)
    t3 = 22
    w3 = text_width("ダーツ練習ラボ", f3, t3)

    main = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(main)
    x0 = (W - w1) / 2
    y1 = 492                 # DARTS のベースライン
    y2 = y1 + 140            # TRAINING LAB のベースライン
    tracked(d, (x0, y1), "DARTS", f1, TEXT, t1)
    tracked(d, (x0, y2), "TRAINING LAB", f2, TEXT, t2)
    sub = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sub)
    tracked(ds, ((W - w3) / 2, y2 + 104), "ダーツ練習ラボ", f3, SUB, t3)
    bb = main.getbbox()
    cap_top = y1 - 181        # Noto Sans Bold の大文字高 ≒ 0.724em
    y_cut = int((cap_top + y1) / 2)
    return main, sub, bb, y_cut

TITLE, SUBT, TBB, Y_CUT = make_title()
TITLE_GLOW = TITLE.filter(ImageFilter.GaussianBlur(18))

def with_alpha(im, a):
    if a >= 0.999:
        return im
    r, g, b, al = im.split()
    al = al.point(lambda v: int(v * clamp(a)))
    return Image.merge("RGBA", (r, g, b, al))

def scaled_about(layer, s, cx, cy, dx=0, dy=0):
    """layer（画面サイズ）を (cx,cy) を中心に s 倍し、(dx,dy) ずらす。"""
    if abs(s - 1) < 1e-4 and dx == 0 and dy == 0:
        return layer
    a = 1 / s
    data = (a, 0, cx - (cx + dx) * a, 0, a, cy - (cy + dy) * a)
    return layer.transform((W, H), Image.AFFINE, data, resample=Image.BICUBIC)


# ---------- A案: リリース ----------
def make_dart_side():
    """横から見た矢（先端が右）。1x 座標で幅 930・高さ 260、先端は (915,130)。"""
    S = 3
    im = Image.new("RGBA", (930 * S, 260 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cy = 130
    P = lambda pts: [(x * S, (cy + y) * S) for x, y in pts]
    d.polygon(P([(12, -112), (78, -112), (236, -9), (236, 9), (78, 112), (12, 112), (52, 0)]), fill=(84, 72, 200))
    d.polygon(P([(12, -112), (78, -112), (236, -9), (200, -9), (60, -96), (24, -100)]), fill=(132, 120, 240))
    d.rectangle([190 * S, (cy - 9) * S, 442 * S, (cy + 9) * S], fill=(40, 37, 64))
    d.rectangle([190 * S, (cy - 6) * S, 442 * S, (cy - 3) * S], fill=(92, 88, 132))
    d.rectangle([442 * S, (cy - 14) * S, 456 * S, (cy + 14) * S], fill=(122, 124, 138))
    d.rounded_rectangle([456 * S, (cy - 19) * S, 722 * S, (cy + 19) * S], radius=6 * S, fill=(148, 154, 170))
    for x in range(472, 712, 13):
        d.rectangle([x * S, (cy - 19) * S, (x + 4) * S, (cy + 19) * S], fill=(88, 93, 108))
    d.rectangle([462 * S, (cy - 15) * S, 716 * S, (cy - 10) * S], fill=(214, 220, 230))
    d.polygon(P([(722, -19), (748, -6), (748, 6), (722, 19)]), fill=(148, 154, 170))
    d.polygon(P([(748, -5), (915, 0), (748, 5)]), fill=(208, 212, 222))
    d.polygon(P([(748, -5), (915, 0), (748, -1)]), fill=(240, 242, 248))
    return im.resize((930, 260), Image.LANCZOS)

DART = make_dart_side()

def paste_dart(frame, tip, sc, ang, alpha):
    if sc <= 0.01 or alpha <= 0.01:
        return
    w, h = max(2, int(930 * sc)), max(2, int(260 * sc))
    im = DART.resize((w, h), Image.LANCZOS).rotate(ang, expand=True, resample=Image.BICUBIC)
    im = with_alpha(im, alpha)
    vx = (915 - 465) * sc
    a = math.radians(ang)
    rvx, rvy = vx * math.cos(a), -vx * math.sin(a)
    x = tip[0] - (im.width / 2 + rvx)
    y = tip[1] - (im.height / 2 + rvy)
    frame.alpha_composite(im, (int(round(x)), int(round(y))))

T_REL, T_ARR = 0.45, 0.85          # 手を離れる / 文字を抜ける

def dart_state_a(t):
    if t < T_REL:
        e = ease_io(t / T_REL)
        return (770 - 95 * e, Y_CUT + 78 - 4 * e), 0.9, 4 + 4 * e, 1.0
    u = (t - T_REL) / (T_ARR - T_REL)
    p = 1 - (1 - clamp(u)) ** 2
    x = lerp(675, 1600, p)
    y = lerp(Y_CUT + 74, Y_CUT, p)
    sc = 0.9 * (0.10 / 0.9) ** p
    ang = lerp(8, 0, ease_out(u * 1.6))
    al = 1.0 if p < 0.82 else clamp(1 - (p - 0.82) / 0.18)
    return (x, y), sc, ang, al

def frame_a(i):
    t = i / FPS
    f = BG.copy()
    # タイトル：矢の先端が通った所から現れ、切り口の上下が閉じる
    if t >= T_REL:
        tip_x = dart_state_a(min(t, T_ARR))[0][0] if t < T_ARR else W + 200
        gap = 26 * (1 - ease_out((t - 0.62) / 0.42)) if t > 0.5 else 26
        s = 1.0 + 0.028 * clamp((t - 0.9) / (DUR - 0.9))
        lay = scaled_about(TITLE, s, W / 2, Y_CUT + 60)
        top = lay.crop((0, 0, W, Y_CUT))
        bot = lay.crop((0, Y_CUT, W, H))
        rv = int(clamp(tip_x, 0, W))
        if rv > 0:
            m = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m).rectangle([0, 0, rv, H], fill=255)
            tl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            tl.paste(top, (int(gap * 0.9), -int(gap / 2)))
            tl.paste(bot, (-int(gap * 0.9), Y_CUT + int(gap / 2)))
            tl.putalpha(Image.fromarray(np.minimum(np.asarray(tl.split()[3]), np.asarray(m))))
            f.alpha_composite(tl)
        fl = 0.85 * (1 - ease_out((t - T_ARR) / 0.4, 2)) if t >= T_ARR else 0
        if fl > 0.01:
            f.alpha_composite(with_alpha(TITLE_GLOW, fl))
        # ライムの切り口（一打）
        la = 1.0 if t < T_ARR + 0.05 else clamp(1 - (t - T_ARR - 0.05) / 0.45)
        if la > 0.01:
            ln = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            x_end = min(rv, TBB[2] + 60)
            ImageDraw.Draw(ln).line([(TBB[0] - 60, Y_CUT), (x_end, Y_CUT)], fill=LIME + (255,), width=5)
            f.alpha_composite(with_alpha(ln.filter(ImageFilter.GaussianBlur(9)), la * 0.9))
            f.alpha_composite(with_alpha(ln, la))
    sa = ease_out((t - 1.15) / 0.45)
    if sa > 0:
        f.alpha_composite(with_alpha(scaled_about(SUBT, 1, 0, 0, 0, 14 * (1 - sa)), sa))
    # 矢（残像つき）
    if t < T_ARR + 0.05:
        if t >= T_REL:
            for k in range(6, 0, -1):
                tk = t - k / 150
                if tk >= T_REL:
                    tip, sc, ang, al = dart_state_a(tk)
                    paste_dart(f, tip, sc, ang, al * 0.28 * (1 - k / 7))
        tip, sc, ang, al = dart_state_a(t)
        paste_dart(f, tip, sc, ang, al)
    return f


# ---------- B案: 着弾 ----------
ORDER = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5]
PB = 5                       # 盤面画像 1mm = 5px
RB = 228
BSZ = 2 * RB * PB
T_HIT = 1.2
HIT_MM = (58 * math.cos(math.radians(-87)), 58 * math.sin(math.radians(-87)))

def make_board():
    S = 2
    P = PB * S
    n = BSZ * S
    c = n / 2
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    mk = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(im)
    box = lambda r: [c - r * P, c - r * P, c + r * P, c + r * P]
    d.ellipse(box(226), fill=(9, 8, 16, 255))
    d.ellipse(box(226), outline=(40, 36, 70, 255), width=3 * S)
    rings = [(170, ((58, 48, 136), (36, 30, 92))), (162, ((22, 19, 40), (11, 10, 19))),
             (107, ((58, 48, 136), (36, 30, 92))), (99, ((22, 19, 40), (11, 10, 19)))]
    for r, cols in rings:
        for i in range(20):
            cc = -90 + 18 * i
            d.pieslice(box(r), cc - 9, cc + 9, fill=cols[i % 2] + (255,))
    d.ellipse(box(15.9), fill=(58, 48, 136, 255))
    d.ellipse(box(6.35), fill=(11, 10, 19, 255))
    wire = (98, 92, 150, 255)
    for r in (170, 162, 107, 99, 15.9, 6.35):
        d.ellipse(box(r), outline=wire, width=int(0.7 * P))
    for i in range(20):
        a = math.radians(-90 + 18 * i - 9)
        d.line([(c + 15.9 * P * math.cos(a), c + 15.9 * P * math.sin(a)),
                (c + 170 * P * math.cos(a), c + 170 * P * math.sin(a))], fill=wire, width=int(0.7 * P))
    fn = ImageFont.truetype(FONT_EN, int(24 * P))
    for i, num in enumerate(ORDER):
        a = math.radians(-90 + 18 * i)
        d.text((c + 196 * P * math.cos(a), c + 196 * P * math.sin(a)), str(num), font=fn,
               fill=(132, 126, 184, 255), anchor="mm")
    dm = ImageDraw.Draw(mk)
    dm.pieslice(box(99), -99, -81, fill=255)          # シングル内側の 20
    dm.ellipse(box(15.9), fill=0)
    return im.resize((BSZ, BSZ), Image.LANCZOS), mk.resize((BSZ, BSZ), Image.LANCZOS)

BOARD, SEGMASK = make_board()

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
SPOT = (0.42 + 0.58 * np.clip(1 - np.sqrt(((xx - W / 2) / (W * 0.55)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2), 0, 1) ** 0.8)
SCRIM = np.clip(1 - np.sqrt(((xx - W / 2) / (W * 0.42)) ** 2 + ((yy - H * 0.5) / (H * 0.42)) ** 2), 0, 1) ** 0.7
del yy, xx

def camera_b(t):
    u = ease_io(t / T_HIT)
    sp = lerp(1080 / 440, 1080 / 255, u)
    cx, cy = 0, lerp(-12, -58, u)
    if t > T_HIT:
        sp *= 1 + 0.07 * clamp((t - T_HIT) / (DUR - T_HIT))
    shx = shy = 0.0
    if t >= T_HIT:
        dt = t - T_HIT
        amp = 11 * math.exp(-dt / 0.085)
        shx = amp * math.sin(2 * math.pi * 27 * dt)
        shy = amp * 0.7 * math.cos(2 * math.pi * 23 * dt)
    return sp, cx, cy, shx, shy

def mm_to_screen(mx, my, cam):
    sp, cx, cy, shx, shy = cam
    return W / 2 + shx + (mx - cx) * sp, H / 2 + shy + (my - cy) * sp

def xf_board(img, cam):
    sp, cx, cy, shx, shy = cam
    k = sp / PB
    c = BSZ / 2
    data = (1 / k, 0, c + cx * PB - (W / 2 + shx) / k, 0, 1 / k, c + cy * PB - (H / 2 + shy) / k)
    return img.transform((W, H), Image.AFFINE, data, resample=Image.BILINEAR)

def make_dart_rear(size):
    S = 3
    n = int(size * 2 * S) + 4
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = n / 2
    R = size * S
    for k in range(4):
        a = math.radians(45 + 90 * k)
        ox, oy = math.cos(a), math.sin(a)
        px, py = -oy, ox
        w0, w1 = R * 0.07, R * 0.16
        pts = [(c + px * w0, c + py * w0), (c + ox * R + px * w1, c + oy * R + py * w1),
               (c + ox * R - px * w1 * 0.2, c + oy * R - py * w1 * 0.2), (c - px * w0, c - py * w0)]
        d.polygon(pts, fill=(98, 86, 214, 255) if k % 2 else (128, 116, 238, 255))
    d.ellipse([c - R * 0.13, c - R * 0.13, c + R * 0.13, c + R * 0.13], fill=(40, 37, 64, 255))
    d.ellipse([c - R * 0.06, c - R * 0.09, c + R * 0.02, c - R * 0.02], fill=(110, 106, 150, 255))
    return im.resize((max(2, n // S), max(2, n // S)), Image.LANCZOS)

DART_REAR = make_dart_rear(220)

def paste_rear(f, pos, size, ang, alpha, dim=1.0):
    if size < 2 or alpha <= 0.01:
        return
    s = int(size * 2) + 2
    im = DART_REAR.resize((s, s), Image.LANCZOS).rotate(ang, resample=Image.BICUBIC)
    if dim < 0.999:
        arr = np.asarray(im).astype(np.float32)
        arr[..., :3] *= dim
        im = Image.fromarray(arr.astype(np.uint8), "RGBA")
    im = with_alpha(im, alpha)
    f.alpha_composite(im, (int(pos[0] - s / 2), int(pos[1] - s / 2)))

def frame_b(i):
    t = i / FPS
    cam = camera_b(t)
    f = BG.copy()
    bd = xf_board(BOARD, cam)
    tp = ease_out((t - 1.32) / 0.55)                  # タイトルの出現
    dark = 1 - 0.66 * ease_io((t - 1.3) / 0.6)
    arr = np.asarray(bd).astype(np.float32)
    arr[..., :3] *= (SPOT * dark)[..., None]
    f.alpha_composite(Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA"))
    # ライムの区画（一打）
    if t >= T_HIT:
        dt = t - T_HIT
        la = (0.42 + 0.58 * math.exp(-dt / 0.14)) * (1 - 0.55 * tp)
        m = xf_board(SEGMASK.convert("RGBA"), cam).split()[0]
        lay = Image.new("RGBA", (W, H), LIME + (0,))
        lay.putalpha(m.point(lambda v: int(v * la)))
        glow = Image.new("RGBA", (W, H), LIME + (0,))
        glow.putalpha(m.filter(ImageFilter.GaussianBlur(30)).point(lambda v: int(min(255, v * la * 1.3))))
        f.alpha_composite(glow)
        f.alpha_composite(lay)
        hx, hy = mm_to_screen(*HIT_MM, cam)
        e = ease_out(dt / 0.45, 2)
        if e < 1:
            ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            r = 18 + 520 * e
            ImageDraw.Draw(ring).ellipse([hx - r, hy - r, hx + r, hy + r], outline=LIME + (int(235 * (1 - e)),),
                                         width=max(1, int(9 * (1 - e)) + 1))
            f.alpha_composite(ring)
    # 矢（後ろから見た形）
    hx, hy = mm_to_screen(*HIT_MM, cam)
    stuck = 24 * cam[0] / (1080 / 255)
    if 0.92 <= t < T_HIT:
        u = (t - 0.92) / (T_HIT - 0.92)
        inv = 1 / (0.075 + 0.925 * u)
        size = stuck * inv
        o = (inv - 1) / (1 / 0.075 - 1)
        pos = (hx + (520 - hx) * o, hy + (1180 - hy) * o)
        paste_rear(f, pos, size, 8 * (1 - u), clamp(u / 0.25))
    elif t >= T_HIT:
        dt = t - T_HIT
        wob = 7 * math.exp(-dt / 0.22) * math.sin(2 * math.pi * 9 * dt)
        paste_rear(f, (hx, hy), stuck, wob, 1.0, dim=dark)
    # タイトル：光った区画から立ち上がる
    if tp > 0:
        sa = np.asarray(f).astype(np.float32)
        sa[..., :3] *= (1 - 0.55 * tp * SCRIM)[..., None]
        f = Image.fromarray(sa.astype(np.uint8), "RGBA")
        cx_t, cy_t = (TBB[0] + TBB[2]) / 2, (TBB[1] + TBB[3]) / 2
        s = lerp(0.1, 1.0, tp) * (1 + 0.025 * clamp((t - 1.9) / (DUR - 1.9)))
        dx, dy = lerp(hx - cx_t, 0, tp), lerp(hy - cy_t, 0, tp)
        f.alpha_composite(with_alpha(scaled_about(TITLE, s, cx_t, cy_t, dx, dy), clamp((t - 1.32) / 0.16)))
        g = 0.7 * (1 - ease_out((t - 1.75) / 0.45, 2)) if t > 1.6 else 0
        if g > 0.01:
            f.alpha_composite(with_alpha(scaled_about(TITLE_GLOW, s, cx_t, cy_t, dx, dy), g))
    sa2 = ease_out((t - 1.95) / 0.45)
    if sa2 > 0:
        f.alpha_composite(with_alpha(scaled_about(SUBT, 1, 0, 0, 0, 14 * (1 - sa2)), sa2))
    return f


# ---------- 効果音（合成） ----------
def bandsweep(x, f0, f1, q=1.2, blk=240):
    y = np.zeros_like(x)
    zi = np.zeros((1, 2))
    n = len(x)
    for s in range(0, n, blk):
        u = s / n
        fc = f0 * (f1 / f0) ** u
        lo, hi = fc / (1 + 1 / (2 * q)), min(fc * (1 + 1 / (2 * q)), SR * 0.45)
        sos = butter(1, [lo, hi], btype="band", fs=SR, output="sos")
        y[s:s + blk], zi = sosfilt(sos, x[s:s + blk], zi=zi)
    return y

def place(buf, sig, t0, pan=0.0):
    i0 = int(t0 * SR)
    if sig.ndim == 1:
        a = (pan + 1) * math.pi / 4
        sig = np.stack([sig * math.cos(a), sig * math.sin(a)], 1)
    n = min(len(sig), len(buf) - i0)
    buf[i0:i0 + n] += sig[:n]

def env(n, attack, tau):
    t = np.arange(n) / SR
    return np.where(t < attack, (t / attack) ** 2, np.exp(-(t - attack) / tau))

def audio_a(rng):
    buf = np.zeros((int(DUR * SR), 2))
    n = int(0.62 * SR)
    w = bandsweep(rng.standard_normal(n), 3400, 520, q=1.0) * env(n, 0.045, 0.13)
    w += sosfilt(butter(2, 380, "low", fs=SR, output="sos"), rng.standard_normal(n)) * env(n, 0.06, 0.12) * 0.6
    pan = np.linspace(-0.55, 0.75, n)
    a = (pan + 1) * np.pi / 4
    place(buf, np.stack([w * np.cos(a), w * np.sin(a)], 1), T_REL - 0.01)
    m = int(0.18 * SR)
    snap = sosfilt(butter(2, 3500, "high", fs=SR, output="sos"), rng.standard_normal(m)) * env(m, 0.0015, 0.012) * 0.55
    tt = np.arange(m) / SR
    snap += np.sin(2 * np.pi * 92 * tt) * np.exp(-tt / 0.07) * 0.45
    place(buf, snap, T_ARR, 0.35)
    return buf

def audio_b(rng):
    buf = np.zeros((int(DUR * SR), 2))
    n = int((T_HIT - 0.95) * SR)
    air = bandsweep(rng.standard_normal(n), 1400, 3800, q=1.3) * (np.linspace(0, 1, n) ** 2.2) * 0.32
    place(buf, air, 0.95, -0.2)
    m = int(0.35 * SR)
    tt = np.arange(m) / SR
    click = sosfilt(butter(2, 2200, "high", fs=SR, output="sos"), rng.standard_normal(m)) * np.exp(-tt / 0.004)
    tone = (np.sin(2 * np.pi * 2350 * tt) * np.exp(-tt / 0.022) * 0.55 +
            np.sin(2 * np.pi * 3720 * tt) * np.exp(-tt / 0.013) * 0.35 +
            np.sin(2 * np.pi * 1120 * tt) * np.exp(-tt / 0.04) * 0.35)
    body = np.sin(2 * np.pi * 165 * tt) * np.exp(-tt / 0.065) * 0.6
    kaa = click * 0.9 + tone + body
    ir = rng.standard_normal(int(0.4 * SR)) * np.exp(-np.arange(int(0.4 * SR)) / SR / 0.11)
    tail = np.convolve(kaa, ir)[:int(0.7 * SR)] * 0.012
    tail = np.stack([tail, np.roll(tail, 331)], 1)
    place(buf, kaa, T_HIT, 0.05)
    place(buf, tail, T_HIT)
    return buf

def write_wav(path, buf):
    buf = buf / np.max(np.abs(buf)) * 0.7          # ピーク -3 dBFS
    wavfile.write(path, SR, (buf * 32767).astype(np.int16))


# ---------- 書き出し ----------
def render(name, frame_fn, audio_fn, keys):
    wav = os.path.join(OUT, f"{name}.wav")
    write_wav(wav, audio_fn(np.random.default_rng(11)))
    mp4 = os.path.join(OUT, f"{name}.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "16",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", mp4]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    shots = {}
    for i in range(NF):
        fr = frame_fn(i).convert("RGB")
        p.stdin.write(fr.tobytes())
        if i in keys:
            shots[i] = fr
        if i % 15 == 0:
            print(name, i, "/", NF, flush=True)
    p.stdin.close()
    p.wait()
    # 確認用：要所のコマ一覧、スマホ幅(390px)の最終コマ
    tw = 480
    th = tw * H // W
    sheet = Image.new("RGB", (tw * len(keys), th + 40), (0, 0, 0))
    ds = ImageDraw.Draw(sheet)
    fs = ImageFont.truetype(FONT_EN, 22)
    for j, k in enumerate(keys):
        sheet.paste(shots[k].resize((tw, th), Image.LANCZOS), (j * tw, 40))
        ds.text((j * tw + 10, 8), f"{k / FPS:.2f}s", font=fs, fill=(220, 220, 220))
    sheet.save(os.path.join(OUT, f"{name}_keyframes.png"))
    shots[keys[-1]].resize((390, 390 * H // W), Image.LANCZOS).save(os.path.join(OUT, f"{name}_phone390.png"))
    os.remove(wav)

if __name__ == "__main__":
    which = sys.argv[1:] or ["A", "B"]
    if "A" in which:
        render("title_A_release", frame_a, audio_a, [0, 12, 18, 24, 30, 45, NF - 1])
    if "B" in which:
        render("title_B_impact", frame_b, audio_b, [0, 30, 36, 40, 48, 60, NF - 1])
