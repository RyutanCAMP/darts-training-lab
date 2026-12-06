# DARTS TRAINING LAB 応募動画 v5（約21.6秒・テンポ重視）
# 見せ場：体験版のサンプル24投をボードに連続で刺し、光った区画がそのままアプリのヒートマップに切り替わる。
# 再レンダリング: python -X utf8 make_film2.py   （shots/ に 03_sample_heat_hi.png が必要）
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import make_titles as mt
from make_titles import (W, H, FPS, SR, LIME, TEXT, BG, clamp, ease_out, ease_io, lerp,
                         with_alpha, scaled_about, place, ORDER, PB, BSZ)
import make_film as f1
from make_film import panel, text_layer, appear, ring, kaa_sig, whoosh, chime, MUTED, shot

OUT = mt.OUT
XF = 0.22

# ---------- サンプル24投（体験版の「24投の結果」と同じ） ----------
ROUNDS = [["IB", "SI5", "SI20"], ["OB", "IB", "SI1"], ["SI20", "SI5", "SO20"], ["IB", "OB", "T5"],
          ["SI20", "SI5", "MISS"], ["OB", "SI1", "SI20"], ["IB", "OB", "SI5"], ["SI20", "T20", "OB"]]
THROWS = [z for r in ROUNDS for z in r]
def pts(z):
    if z in ("IB", "OB"): return 50
    if z == "MISS": return 0
    n = int(z[2:] if z[:2] in ("SI", "SO") else z[1:])
    return n * 3 if z[0] == "T" else n
assert sum(pts(z) for z in THROWS) == 667

def seg_angle(n):
    return -90 + 18 * ORDER.index(n)

RADII = {"SI": (17, 99), "SO": (107, 162), "T": (99, 107), "OB": (6.35, 15.9), "IB": (0, 6.35)}
def zone_key(z):
    if z in ("IB", "OB", "MISS"): return z, None
    k = z[:2] if z[:2] in ("SI", "SO") else z[0]
    return k, int(z[len(k):])

def zone_mask(z):
    k, n = zone_key(z)
    m = Image.new("L", (BSZ, BSZ), 0)
    d = ImageDraw.Draw(m)
    c = BSZ / 2
    box = lambda r: [c - r * PB, c - r * PB, c + r * PB, c + r * PB]
    r0, r1 = RADII[k]
    if n is None:
        d.ellipse(box(r1), fill=255); d.ellipse(box(r0), fill=0) if r0 > 0 else None
    else:
        a = seg_angle(n)
        d.pieslice(box(r1), a - 9, a + 9, fill=255); d.ellipse(box(r0), fill=0)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255

ZONES = sorted(set(THROWS) - {"MISS"})
MASKS = {z: zone_mask(z) for z in ZONES}
rng0 = np.random.default_rng(5)
def hit_point(z):
    if z == "MISS":
        a = math.radians(seg_angle(11) + 4); r = 188
    else:
        k, n = zone_key(z)
        r0, r1 = RADII[k]
        r = rng0.uniform(r0 + (r1 - r0) * 0.2, r1 - (r1 - r0) * 0.2) if k != "IB" else rng0.uniform(0, 4)
        a = math.radians((seg_angle(n) if n else rng0.uniform(0, 360)) + (rng0.uniform(-5, 5) if n else 0))
    return r * math.cos(a), r * math.sin(a)
HITS = [hit_point(z) for z in THROWS]

# ---------- 場面 R：24投の連打 → 問い → マッチカット ----------
SP_R = 1080 / 452                      # 盤面全体が入る倍率（px/mm）
BC = (700, 548)                        # 盤面中心の画面位置
T0R, DT, RP = 0.35, 0.13, 0.45         # 最初の着弾、同じラウンド内の間隔、ラウンド周期
def hit_time(j):
    return T0R + (j // 3) * RP + (j % 3) * DT
T_LAST = hit_time(23)
T_Q1, T_Q2 = T_LAST + 0.35, T_LAST + 0.85
T_MC = T_LAST + 2.05                    # マッチカット開始
DUR_R = T_MC + 0.5

def cam_r(t):
    sp = SP_R * (1 + 0.035 * ease_io(t / T_LAST))
    shx = shy = 0.0
    for j in range(24):
        dt = t - hit_time(j)
        if 0 <= dt < 0.12:
            a = 5 * math.exp(-dt / 0.035)
            shx += a * math.sin(2 * math.pi * 30 * dt + j); shy += a * 0.6 * math.cos(2 * math.pi * 26 * dt)
    cx = (W / 2 - BC[0]) / sp
    cy = (H / 2 - BC[1]) / sp
    return sp, cx, cy, shx, shy

FBIG = ImageFont.truetype(mt.FONT_EN, 150)
FMID = ImageFont.truetype(mt.FONT_EN, 40)
FJP = ImageFont.truetype(mt.FONT_JP, 40)
CAP_R = text_layer([("24投を、", TEXT), ("区画ごとに記録。", LIME)], 1240, 150, 64, gap=1.25)
NOTE_R = text_layer([("演出：体験版の架空サンプル24投をボード上で再現", MUTED)], 1840 - 640, 1040, 26)
Q1 = text_layer([("合計 667点。", TEXT)], W / 2, 470, 110, align="center")
Q2 = text_layer([[("でも、", TEXT), ("次は何を練習する？", LIME)]], W / 2, 640, 88, align="center")

S03H = shot("03_sample_heat_hi")
HI_PPM = 330 * 3 / 456                 # 高解像度画面の px/mm（SVG viewBox ±228）
HI_C = (1068, 1602.3)                  # 高解像度画面での盤面中心
HCROP = (240, 1044, 1896, 2410)        # 盤面パネルの切り出し（高解像度座標）
def heat_panel():
    c = S03H.crop(HCROP)
    m = Image.new("L", c.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, c.width - 1, c.height - 1], radius=48, fill=255)
    c.putalpha(m)
    return c
HP = heat_panel()
def place_heat(f, center, sc, alpha=1.0):
    im = HP.resize((max(1, int(HP.width * sc)), max(1, int(HP.height * sc))), Image.LANCZOS)
    ox = center[0] - (HI_C[0] - HCROP[0]) * sc
    oy = center[1] - (HI_C[1] - HCROP[1]) * sc
    f.alpha_composite(with_alpha(im, alpha), (int(round(ox)), int(round(oy))))

def heat_image(t):
    acc = np.zeros((BSZ, BSZ), np.float32)
    cnt = {}
    flash = {}
    for j, z in enumerate(THROWS):
        if hit_time(j) <= t and z != "MISS":
            cnt[z] = cnt.get(z, 0) + 1
            flash[z] = max(flash.get(z, 0), math.exp(-(t - hit_time(j)) / 0.12))
    for z, c in cnt.items():
        a = 0.22 + 0.62 * c / 5 + 0.35 * flash[z]
        np.maximum(acc, MASKS[z] * min(1, a), out=acc)
    return Image.fromarray((acc * 255).astype(np.uint8), "L")

def counter(f, t, alpha):
    if alpha <= 0: return
    n = sum(1 for j in range(24) if hit_time(j) <= t)
    score = sum(pts(THROWS[j]) for j in range(n))
    rnd = min(8, n // 3 + 1) if n < 24 else 8
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x = 1240
    d.text((x, 370), "COUNT-UP", font=FMID, fill=MUTED, anchor="ls")
    d.text((x, 535), f"{score}", font=FBIG, fill=LIME, anchor="ls")
    d.text((x + FBIG.getlength(f"{score}") + 14, 535), "点", font=FJP, fill=TEXT, anchor="ls")
    d.text((x, 612), f"R{rnd}  ·  {n} / 24投", font=FJP, fill=TEXT, anchor="ls")
    for k in range(24):                                    # 24投の進み具合
        xx, yy = x + (k % 12) * 44, 660 + (k // 12) * 44
        fill = (LIME if THROWS[k] != "MISS" else (120, 110, 150)) + (255,) if k < n else (60, 54, 96, 255)
        d.rounded_rectangle([xx, yy, xx + 32, yy + 32], radius=8, fill=fill)
    f.alpha_composite(with_alpha(lay, alpha))

def scene_r(t):
    cam = cam_r(t)
    f = BG.copy()
    bd = mt.xf_board(mt.BOARD, cam)
    dark = 1 - 0.6 * ease_io((t - T_LAST - 0.25) / 0.4)
    arr = np.asarray(bd).astype(np.float32)
    arr[..., :3] *= dark
    f.alpha_composite(Image.fromarray(arr.astype(np.uint8), "RGBA"))
    hm = mt.xf_board(heat_image(t).convert("RGBA"), cam).split()[0]
    la = 1 - 0.35 * ease_io((t - T_LAST - 0.25) / 0.4)
    glow = Image.new("RGBA", (W, H), LIME + (0,))
    glow.putalpha(hm.filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * 0.8 * la)))
    lay = Image.new("RGBA", (W, H), LIME + (0,))
    lay.putalpha(hm.point(lambda v: int(v * la)))
    f.alpha_composite(glow); f.alpha_composite(lay)
    # 刺さっている矢（ラウンドごとに抜く）
    cur = min(7, int(max(0, t - T0R + 0.2) // RP))
    stuck = 20 * cam[0] / SP_R
    for j in range(24):
        th = hit_time(j)
        hx, hy = mt.mm_to_screen(*HITS[j], cam)
        if th - 0.09 <= t < th:
            u = (t - (th - 0.09)) / 0.09
            inv = 1 / (0.12 + 0.88 * u)
            o = (inv - 1) / (1 / 0.12 - 1)
            mt.paste_rear(f, (hx + (380 - hx) * o, hy + (1250 - hy) * o), stuck * inv, 0, clamp(u / 0.3))
        elif t >= th:
            gone = (j // 3) < cur or (t > T_LAST + 0.25)
            fade = 1.0
            if gone:
                tend = (T0R + (j // 3 + 1) * RP - 0.06) if t <= T_LAST + 0.25 else T_LAST + 0.25
                fade = 1 - clamp((t - tend) / 0.08)
            if fade > 0:
                wob = 6 * math.exp(-(t - th) / 0.15) * math.sin(2 * math.pi * 10 * (t - th))
                mt.paste_rear(f, (hx, hy), stuck, wob, fade, dim=dark)
    for j in range(24):
        if THROWS[j] != "MISS":
            hx, hy = mt.mm_to_screen(*HITS[j], cam)
            ring(f, hx, hy, t, hit_time(j), r0=8, r1=70, dur=0.22, width=5)
    ca = 1 - ease_io((t - T_LAST - 0.15) / 0.3)
    if ca > 0:
        appear(f, with_alpha(CAP_R, ca), t, 0.05, dur=0.25)
        counter(f, t, ca * ease_out((t - 0.1) / 0.25))
    f.alpha_composite(NOTE_R)
    # 問い
    qa = 1 - ease_io((t - T_MC + 0.1) / 0.25)
    if qa > 0:
        if t >= T_Q1:
            e = ease_out((t - T_Q1) / 0.22)
            f.alpha_composite(with_alpha(scaled_about(Q1, lerp(1.35, 1, e), W / 2, 430), e * qa))
        if t >= T_Q2:
            e = ease_out((t - T_Q2) / 0.22)
            f.alpha_composite(with_alpha(scaled_about(Q2, lerp(1.2, 1, e), W / 2, 610), e * qa))
    # マッチカット：同じ位置・大きさのアプリのヒートマップへ
    if t >= T_MC:
        u = ease_io((t - T_MC) / 0.45)
        place_heat(f, (BC[0] + cam[3], BC[1] + cam[4]), cam[0] / HI_PPM, u)
    return f

# ---------- 場面 H：アプリのヒートマップ ----------
H_END_SC = 0.53
H_END_C = (110 + (HI_C[0] - HCROP[0]) * H_END_SC, 250 + (HI_C[1] - HCROP[1]) * H_END_SC)
CAP_H = text_layer([("刺さった区画が、", TEXT), [("ヒートマップ", LIME), ("で見える。", TEXT)]], 1080, 380, 72)
CAP_Hs = text_layer([("いちばん多いのは", MUTED), ("内側シングル20（5投）", TEXT)], 1080, 650, 46, gap=1.5)
DUR_H = 3.3
def scene_h(t):
    f = BG.copy()
    u = ease_io(t / 0.6)
    sc0 = cam_r(DUR_R)[0] / HI_PPM
    sc = lerp(sc0, H_END_SC, u) * (1 + 0.05 * clamp((t - 0.6) / (DUR_H - 0.6)))
    c = (lerp(BC[0], H_END_C[0], u), lerp(BC[1], H_END_C[1], u))
    place_heat(f, c, sc)
    hot = (c[0] + 0 * sc, c[1] - 60 * HI_PPM * sc)          # 内側シングル20 の中ほど
    ring(f, hot[0], hot[1], t, 0.75, r1=200, dur=0.5)
    appear(f, CAP_H, t, 0.35, dur=0.3)
    appear(f, CAP_Hs, t, 0.9, dur=0.3)
    f.alpha_composite(f1.NOTE)
    return f

# ---------- 場面 N：次の練習（スピード版） ----------
DUR_N = 3.6
HL_N = 0.95
def scene_n(t):
    f = BG.copy()
    pi = ease_out(t / 0.35)
    s = lerp(1.12, 1.0, pi) * (1 + 0.04 * t / DUR_N)
    f.alpha_composite(with_alpha(scaled_about(f1.P5, s, W / 2, 600), pi))
    if t >= HL_N:
        e = ease_out((t - HL_N) / 0.25)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        x0, y0, x1, y1 = f1.BOX5
        cx, cy = W / 2, 600
        x0, x1 = cx + (x0 - cx) * s, cx + (x1 - cx) * s
        y0, y1 = cy + (y0 - cy) * s, cy + (y1 - cy) * s
        pad = 10 + 40 * (1 - e)
        ImageDraw.Draw(lay).rounded_rectangle([x0 - pad, y0 - pad, x1 + pad, y1 + pad], radius=18,
                                              outline=LIME + (int(255 * e),), width=7)
        f.alpha_composite(lay.filter(ImageFilter.GaussianBlur(7)))
        f.alpha_composite(lay)
    appear(f, f1.C5, t, 0.1, dur=0.28)
    f.alpha_composite(f1.NOTE)
    return f

# ---------- 構成 ----------
TITLE_OFS = 15                                       # B案の最初の 0.5 秒を詰める
def scene_title(t):
    return mt.frame_b(int(round(t * FPS)) + TITLE_OFS)

def scene_e(t):
    return f1.s6(t)

SCENES = [("title", scene_title, 2.8), ("rapid", scene_r, DUR_R), ("heat", scene_h, DUR_H),
          ("next", scene_n, DUR_N), ("end", scene_e, 4.4)]
STARTS = np.cumsum([0] + [d for _, _, d in SCENES])
TOTAL = float(STARTS[-1])
NF = int(round(TOTAL * FPS))
CUT_HARD = {2}                                       # マッチカットはクロスフェードなし

_last = {}
def last_frame(k):
    if k not in _last:
        _, fn, d = SCENES[k]
        _last[k] = fn(d - 1 / FPS).convert("RGB")
    return _last[k]

def frame(i):
    gt = i / FPS
    k = min(int(np.searchsorted(STARTS, gt, side="right") - 1), len(SCENES) - 1)
    _, fn, d = SCENES[k]
    lt = gt - STARTS[k]
    fr = fn(lt).convert("RGB")
    if k > 0 and lt < XF and k not in CUT_HARD:
        bg = BG.convert("RGB")
        u = lt / XF
        fr = Image.blend(last_frame(k - 1), bg, ease_io(u / 0.5)) if u < 0.5 else Image.blend(bg, fr, ease_io((u - 0.5) / 0.5))
    return fr

# ---------- 音 ----------
def build_audio():
    rng = np.random.default_rng(9)
    buf = np.zeros((int(TOTAL * SR) + SR, 2))
    tb = mt.audio_b(np.random.default_rng(11))[int(TITLE_OFS / FPS * SR):]
    n = min(len(tb), int(STARTS[1] * SR + 0.3 * SR))
    fade = np.ones(n); fade[-int(0.3 * SR):] = np.linspace(1, 0, int(0.3 * SR))
    buf[:n] += tb[:n] * fade[:, None]
    r0 = STARTS[1]
    for j in range(24):
        if THROWS[j] == "MISS":
            place(buf, whoosh(rng, 0.18, 3000, 1500, 0.25), r0 + hit_time(j) - 0.05, 0.4)
        else:
            p = 1.0 + rng.uniform(-0.06, 0.06)
            place(buf, kaa_sig(rng, pitch=p, gain=0.55 + 0.1 * (j % 3)), r0 + hit_time(j), (HITS[j][0] / 228) * 0.6)
    for k in range(1, 8):
        place(buf, whoosh(rng, 0.16, 1800, 900, 0.12), r0 + T0R + k * RP - 0.07, 0.0)
    place(buf, kaa_sig(rng, pitch=0.8, gain=0.9), r0 + T_Q1, 0.0)
    place(buf, whoosh(rng, 0.45, 3200, 600, 0.3), r0 + T_MC - 0.05, 0.0)
    place(buf, chime(rng, 0.3), STARTS[2] + 0.75, 0.0)
    place(buf, whoosh(rng, 0.3, 2600, 800, 0.2), STARTS[3] - 0.08, 0.0)
    place(buf, chime(rng, 0.3), STARTS[3] + HL_N, 0.1)
    place(buf, whoosh(rng, 0.3, 2600, 800, 0.2), STARTS[4] - 0.08, 0.0)
    place(buf, kaa_sig(rng, gain=1.0), STARTS[4] + f1.LAND6, 0.0)
    buf = buf[:int(TOTAL * SR)]
    buf = buf / np.max(np.abs(buf))
    return np.tanh(buf * 2.2) / np.tanh(2.2)

def main():
    wav = os.path.join(OUT, "film2.wav")
    mt.write_wav(wav, build_audio())
    mp4 = os.path.join(OUT, sys.argv[1] if len(sys.argv) > 1 else "darts_training_lab_contest_v5.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "17",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", mp4]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    want = sorted(set(int(x * FPS) for x in [1.2, STARTS[1] + 0.9, STARTS[1] + 2.6, STARTS[1] + T_LAST + 0.05,
                                             STARTS[1] + T_Q2 + 0.4, STARTS[1] + T_MC + 0.3, STARTS[2] + 0.3,
                                             STARTS[2] + 2.0, STARTS[3] + 2.0, STARTS[4] + 3.5]))
    keys = {}
    for i in range(NF):
        fr = frame(i)
        p.stdin.write(fr.tobytes())
        if i in want: keys[i] = fr
        if i % 60 == 0: print(i, "/", NF, flush=True)
    p.stdin.close(); p.wait()
    tw, cols = 640, 5
    th = tw * H // W
    sheet = Image.new("RGB", (tw * cols, (th + 36) * math.ceil(len(want) / cols)), (0, 0, 0))
    ds = ImageDraw.Draw(sheet)
    for j, i in enumerate(want):
        x, y = (j % cols) * tw, (j // cols) * (th + 36)
        sheet.paste(keys[i].resize((tw, th), Image.LANCZOS), (x, y + 36))
        ds.text((x + 8, y + 6), f"{i / FPS:.2f}s", font=ImageFont.truetype(mt.FONT_EN, 22), fill=(230, 230, 230))
    sheet.save(os.path.join(OUT, "film_v5_keyframes.png"))
    os.remove(wav)
    print("TOTAL", TOTAL, "rapid", STARTS[1], "T_LAST", T_LAST, "T_MC", T_MC)

if __name__ == "__main__":
    main()
