# DARTS TRAINING LAB 応募動画（本編・約31秒）
# 冒頭は make_titles.py の B案（着弾）。画面素材は capture_app.py で撮った体験版の実画面（shots/）。
# 再レンダリング: python -X utf8 capture_app.py <体験版フォルダ> → python -X utf8 make_film.py
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import make_titles as mt
from make_titles import (W, H, FPS, SR, LIME, TEXT, SUB, BG, clamp, ease_out, ease_io, lerp,
                         with_alpha, scaled_about, bandsweep, place, env)
from scipy.signal import butter, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, "shots")
OUT = mt.OUT
FONT_JP = mt.FONT_JP
MUTED = (182, 197, 190)
XF = 0.4                                     # 場面転換のクロスフェード秒

def shot(name):
    return Image.open(os.path.join(SHOTS, name + ".png")).convert("RGBA")

S02, S03, S04, S05 = shot("02_sample_result"), shot("03_sample_heat"), shot("04_play_empty"), shot("05_play_s20")

def panel(img, box, scale, pos, radius=22):
    """スクリーンショットの一部を角丸＋影つきで画面レイヤーに置く。"""
    c = img.crop(box)
    c = c.resize((int(c.width * scale), int(c.height * scale)), Image.LANCZOS)
    m = Image.new("L", c.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, c.width - 1, c.height - 1], radius=radius, fill=255)
    c.putalpha(m)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pos[0] + 8, pos[1] + 22, pos[0] + c.width + 8, pos[1] + c.height + 22],
                                         radius=radius, fill=(0, 0, 0, 190))
    sh = sh.filter(ImageFilter.GaussianBlur(24))
    lay.alpha_composite(sh)
    ImageDraw.Draw(lay).rounded_rectangle([pos[0] - 2, pos[1] - 2, pos[0] + c.width + 1, pos[1] + c.height + 1],
                                          radius=radius + 2, fill=(70, 62, 130, 255))
    lay.alpha_composite(c, pos)
    return lay

def text_layer(lines, x, y, size, gap=1.32, align="left"):
    """lines: [(文字, 色)] または [[(文字,色),(文字,色)]]（1行に色違い）"""
    f = ImageFont.truetype(FONT_JP, size)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k, ln in enumerate(lines):
        parts = ln if isinstance(ln, list) else [ln]
        tw = sum(f.getlength(s) for s, _ in parts)
        xx = x - tw / 2 if align == "center" else x
        yy = y + k * size * gap
        for s, col in parts:
            d.text((xx + 3, yy + 4), s, font=f, fill=(0, 0, 0, 170), anchor="ls")
            d.text((xx, yy), s, font=f, fill=col, anchor="ls")
            xx += f.getlength(s)
    return lay

def appear(f, lay, t, t0, dur=0.45, rise=18):
    a = ease_out((t - t0) / dur)
    if a > 0:
        f.alpha_composite(with_alpha(scaled_about(lay, 1, 0, 0, 0, rise * (1 - a)), a))

def ring(f, cx, cy, t, t0, r0=20, r1=260, dur=0.5, width=8, col=LIME):
    e = ease_out((t - t0) / dur, 2)
    if t < t0 or e >= 1:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    r = lerp(r0, r1, e)
    ImageDraw.Draw(lay).ellipse([cx - r, cy - r, cx + r, cy + r], outline=col + (int(240 * (1 - e)),),
                                width=max(1, int(width * (1 - e)) + 1))
    f.alpha_composite(lay)

NOTE = text_layer([("画面：コンテスト体験版（架空のサンプル24投）", MUTED)], 1840 - 600, 1040, 26)
NOTE_PLAY = text_layer([("画面：コンテスト体験版（手入力）／ボードとの実機連携は開発版で試験中", MUTED)], 1840 - 900, 1040, 26)

# ---------- 場面 ----------
# S2: 合計点だけでは見えない
P2 = panel(S02, (120, 483, 866, 824), 1.12, (int(W / 2 - 746 * 1.12 / 2), 560))
C2a = text_layer([("合計 667点。", TEXT)], W / 2, 250, 92, align="center")
C2b = text_layer([[("でも、", TEXT), ("次は何を練習する？", LIME)]], W / 2, 400, 80, align="center")
def s2(t):
    f = BG.copy()
    s = 1.0 + 0.04 * t / 4.5
    a = 1 - 0.55 * ease_io((t - 1.7) / 0.5)
    f.alpha_composite(with_alpha(scaled_about(P2, s, W / 2, 740), a))
    appear(f, C2a, t, 0.25)
    appear(f, C2b, t, 1.7)
    f.alpha_composite(NOTE)
    return f

# S3: 刺さった区画を1投ずつ記録（0点 → 20点）
SC3 = 1.18
SCS3 = 0.9
BP3, SP3 = (190, 255), (960, 330)
B3 = panel(S05, (234, 598, 834, 1184), SC3, BP3)
ST0 = panel(S04, (972, 522, 1800, 800), SCS3, SP3)
ST1 = panel(S05, (972, 522, 1800, 800), SCS3, SP3)
C3 = text_layer([[("刺さった区画を、", TEXT), ("1投ずつ記録。", LIME)]], 190, 175, 76)
HIT3 = 2.2
S20_3 = (BP3[0] + (534 - 234) * SC3, BP3[1] + (790 - 598) * SC3)    # 盤面の内側シングル20
SCORE3 = (SP3[0] + (1075 - 972) * SCS3, SP3[1] + (715 - 522) * SCS3)
C3s = text_layer([("内側シングル20 → 20点", TEXT)], SP3[0] + 30, SP3[1] + 370, 54)
def s3(t):
    f = BG.copy()
    s = 1.0 + 0.035 * t / 6
    f.alpha_composite(scaled_about(B3, s, 960, 600))
    st = ST1 if t >= HIT3 else ST0
    f.alpha_composite(scaled_about(st, s, 960, 600))
    if t >= HIT3:
        fl = 1 - ease_out((t - HIT3) / 0.5)
        if fl > 0:
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            x, y = SCORE3
            ImageDraw.Draw(g).ellipse([x - 140, y - 110, x + 140, y + 110], fill=LIME + (int(110 * fl),))
            f.alpha_composite(g.filter(ImageFilter.GaussianBlur(40)))
    ring(f, *S20_3, t, HIT3, r1=200)
    appear(f, C3, t, 0.2)
    appear(f, C3s, t, HIT3 + 0.15)
    f.alpha_composite(NOTE_PLAY)
    return f

# S4: ヒートマップ
SC4 = 1.06
X4 = 110
P4 = panel(S03, (120, 522, 948, 1205), SC4, (X4, 250))
C4 = text_layer([("刺さった区画が、", TEXT), [("ヒートマップ", LIME), ("で見える。", TEXT)]], 1080, 380, 72)
C4s = text_layer([("いちばん多いのは", MUTED), ("内側シングル20（5投）", TEXT)], 1080, 650, 46, gap=1.5)
HOT4 = (X4 + (534 - 120) * SC4, 250 + (690 - 522) * SC4)
def s4(t):
    f = BG.copy()
    s = 1.0 + 0.10 * ease_io(t / 5.5)
    f.alpha_composite(scaled_about(P4, s, HOT4[0], HOT4[1]))
    ring(f, HOT4[0], HOT4[1], t, 1.5, r1=230, dur=0.6)
    appear(f, C4, t, 0.25)
    appear(f, C4s, t, 1.6)
    f.alpha_composite(NOTE)
    return f

# S5: 次の練習
SC5 = 1.42
X5, Y5 = int(W / 2 - 828 * SC5 / 2), 300
P5 = panel(S03, (972, 522, 1800, 941), SC5, (X5, Y5))
C5 = text_layer([[("投球順のブル率から、", TEXT), ("次の練習", LIME), ("が決まる。", TEXT)]], W / 2, 200, 68, align="center")
BOX5 = (X5 + 549 * SC5, Y5 + 245 * SC5, X5 + 795 * SC5, Y5 + 335 * SC5)
HL5 = 1.8
def s5(t):
    f = BG.copy()
    s = 1.0 + 0.03 * t / 5.5
    f.alpha_composite(scaled_about(P5, s, W / 2, 600))
    if t >= HL5:
        e = ease_out((t - HL5) / 0.35)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        x0, y0, x1, y1 = BOX5
        cx, cy = W / 2, 600
        x0, x1 = cx + (x0 - cx) * s, cx + (x1 - cx) * s
        y0, y1 = cy + (y0 - cy) * s, cy + (y1 - cy) * s
        pad = 10 + 30 * (1 - e)
        ImageDraw.Draw(lay).rounded_rectangle([x0 - pad, y0 - pad, x1 + pad, y1 + pad], radius=18,
                                              outline=LIME + (int(255 * e),), width=6)
        f.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6)))
        f.alpha_composite(lay)
    appear(f, C5, t, 0.2)
    f.alpha_composite(NOTE)
    return f

# S6: 締め
TAG6 = text_layer([[("投げた一投が、", TEXT), ("次の練習", LIME), ("につながる。", TEXT)]], W / 2, 900, 58, align="center")
URL6 = text_layer([("ダーツ台がなくても、サンプル24投で体験できます", MUTED)], W / 2, 975, 34, align="center")
LAND6 = 0.5
def s6(t):
    f = BG.copy()
    up = -70
    tp = ease_out((t - 0.15) / 0.45)
    s = lerp(1.25, 1.0, tp)
    lay = scaled_about(mt.TITLE, s, W / 2, 470, 0, up)
    f.alpha_composite(with_alpha(lay, clamp((t - 0.15) / 0.2)))
    g = 0.8 * (1 - ease_out((t - LAND6) / 0.5, 2)) if t >= LAND6 else 0
    if g > 0.01:
        f.alpha_composite(with_alpha(scaled_about(mt.TITLE_GLOW, s, W / 2, 470, 0, up), g))
    appear(f, scaled_about(mt.SUBT, 1, 0, 0, 0, up), t, 0.8)
    appear(f, TAG6, t, 1.3)
    appear(f, URL6, t, 1.9)
    return f

SCENES = [("title", mt.frame_b, 4.5), ("s2", s2, 4.5), ("s3", s3, 6.0), ("s4", s4, 5.5), ("s5", s5, 5.5), ("s6", s6, 5.0)]
STARTS = np.cumsum([0] + [d for _, _, d in SCENES])
TOTAL = float(STARTS[-1])
NF = int(round(TOTAL * FPS))

def scene_at(gt):
    k = int(np.searchsorted(STARTS, gt, side="right") - 1)
    return min(k, len(SCENES) - 1)

_last = {}
def last_frame(k):
    if k not in _last:
        name, fn, d = SCENES[k]
        _last[k] = (mt.frame_b(int(d * FPS) - 1) if fn is mt.frame_b else fn(d)).convert("RGB")
    return _last[k]

def frame(i):
    gt = i / FPS
    k = scene_at(gt)
    name, fn, d = SCENES[k]
    lt = gt - STARTS[k]
    fr = (fn(i) if fn is mt.frame_b else fn(lt)).convert("RGB")
    if k > 0 and lt < XF:                              # 前の場面 → 背景 → 次の場面（重ならない）
        bg = BG.convert("RGB")
        u = lt / XF
        fr = Image.blend(last_frame(k - 1), bg, ease_io(u / 0.5)) if u < 0.5 else Image.blend(bg, fr, ease_io((u - 0.5) / 0.5))
    return fr

# ---------- 音 ----------
def kaa_sig(rng, pitch=1.0, gain=1.0):
    m = int(0.35 * SR)
    tt = np.arange(m) / SR
    click = sosfilt(butter(2, 2200, "high", fs=SR, output="sos"), rng.standard_normal(m)) * np.exp(-tt / 0.004)
    tone = (np.sin(2 * np.pi * 2350 * pitch * tt) * np.exp(-tt / 0.022) * 0.55 +
            np.sin(2 * np.pi * 3720 * pitch * tt) * np.exp(-tt / 0.013) * 0.35 +
            np.sin(2 * np.pi * 1120 * pitch * tt) * np.exp(-tt / 0.04) * 0.35)
    body = np.sin(2 * np.pi * 165 * tt) * np.exp(-tt / 0.065) * 0.6
    return (click * 0.9 + tone + body) * gain

def whoosh(rng, dur=0.4, f0=2600, f1=700, gain=0.35):
    n = int(dur * SR)
    return bandsweep(rng.standard_normal(n), f0, f1, q=1.0) * env(n, 0.06, dur / 4) * gain

def chime(rng, gain=0.35):
    m = int(0.6 * SR)
    tt = np.arange(m) / SR
    return (np.sin(2 * np.pi * 1320 * tt) * 0.6 + np.sin(2 * np.pi * 1980 * tt) * 0.3) * np.exp(-tt / 0.16) * \
        np.minimum(1, tt / 0.004) * gain

def build_audio():
    rng = np.random.default_rng(7)
    buf = np.zeros((int(TOTAL * SR) + SR, 2))
    tb = mt.audio_b(np.random.default_rng(11))
    buf[:len(tb)] += tb
    for k in range(1, len(SCENES)):
        place(buf, whoosh(rng, gain=0.22), STARTS[k] - 0.12, 0.0)
    place(buf, kaa_sig(rng, gain=0.85), STARTS[2] + HIT3, -0.15)
    place(buf, chime(rng, 0.30), STARTS[3] + 1.5, 0.0)
    place(buf, chime(rng, 0.30), STARTS[4] + HL5, 0.1)
    place(buf, kaa_sig(rng, gain=1.0), STARTS[5] + LAND6, 0.0)
    buf = buf[:int(TOTAL * SR)]
    buf = buf / np.max(np.abs(buf))
    buf = np.tanh(buf * 2.2) / np.tanh(2.2)          # 軽いリミッター（短い効果音を聞こえやすく）
    return buf * (0.89 / 0.7)                         # write_wav の 0.7 倍と合わせてピーク約 -1 dBFS

def main():
    wav = os.path.join(OUT, "film.wav")
    mt.write_wav(wav, build_audio())
    mp4 = os.path.join(OUT, sys.argv[1] if len(sys.argv) > 1 else "darts_training_lab_contest.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "17",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", mp4]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    keys = {}
    want = [int((STARTS[k] + d) * FPS) for k, d in [(1, 0.6), (1, 3.0), (2, 1.0), (2, 3.0), (3, 3.0), (4, 3.5), (5, 0.9), (5, 4.5)]]
    for i in range(NF):
        fr = frame(i)
        p.stdin.write(fr.tobytes())
        if i in want:
            keys[i] = fr
        if i % 60 == 0:
            print(i, "/", NF, flush=True)
    p.stdin.close(); p.wait()
    tw = 640; th = tw * H // W
    cols = 4
    sheet = Image.new("RGB", (tw * cols, (th + 36) * math.ceil(len(want) / cols)), (0, 0, 0))
    ds = ImageDraw.Draw(sheet)
    for j, i in enumerate(want):
        x, y = (j % cols) * tw, (j // cols) * (th + 36)
        sheet.paste(keys[i].resize((tw, th), Image.LANCZOS), (x, y + 36))
        ds.text((x + 8, y + 6), f"{i / FPS:.1f}s", font=ImageFont.truetype(mt.FONT_EN, 22), fill=(230, 230, 230))
    sheet.save(os.path.join(OUT, "film_keyframes.png"))
    for i in want[1::2]:
        keys[i].resize((390, 390 * H // W), Image.LANCZOS).save(os.path.join(OUT, f"film_phone_{i / FPS:04.1f}s.png"))
    os.remove(wav)

if __name__ == "__main__":
    main()
