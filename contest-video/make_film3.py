# DARTS TRAINING LAB 応募動画 v6：v5 に唐川さんの実写（投げる腕・ブルに3本の写真・本物の着弾音）を追加
# 顔が入らないように投球動画は腕の側だけを切り出す。写真はロゴが入らない帯だけを使う。
# 再レンダリング: python -X utf8 make_film3.py
import glob, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
import make_titles as mt
from make_titles import W, H, FPS, SR, LIME, TEXT, BG, clamp, ease_out, ease_io, lerp, with_alpha, scaled_about, place
import make_film as f1
from make_film import text_layer, appear, ring, kaa_sig, whoosh, chime, MUTED
import make_film2 as f2
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
PH = os.path.join(HERE, "photos")
OUT = mt.OUT
THROW_SRC = glob.glob(os.path.join(PH, "c934*.mp4"))[0]
BULL_PHOTO = glob.glob(os.path.join(PH, "*1FD132B8*.jpg"))[0]       # ブルに3本刺さった写真

SRC_T0 = 2.75            # 投球動画の使い始め（3.88 秒に本物の着弾音）
SRC_HIT = 3.88
CUT = SRC_HIT - SRC_T0 - 0.03
CROP = (0, 0, 580, 720)  # 顔が入らない左側（腕と矢）

def load_throw():
    n = int(round((CUT + 0.1) * FPS))
    cmd = ["ffmpeg", "-v", "error", "-ss", str(SRC_T0), "-i", THROW_SRC, "-frames:v", str(n), "-vf",
           f"fps={FPS},crop={CROP[2]}:{CROP[3]}:{CROP[0]}:{CROP[1]}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, CROP[3], CROP[2], 3)
    return [Image.fromarray(x) for x in fr]

def load_audio_src():
    cmd = ["ffmpeg", "-v", "error", "-ss", str(SRC_T0), "-t", "2.2", "-i", THROW_SRC, "-ac", "2", "-ar", str(SR),
           "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).reshape(-1, 2).astype(np.float64) / 32768

THROW = load_throw()
TSC = 1.38
TPOS = (150, int((H - CROP[3] * TSC) / 2))
def throw_panel(im):
    c = im.resize((int(im.width * TSC), int(im.height * TSC)), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", c.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, c.width - 1, c.height - 1], radius=26, fill=255)
    c.putalpha(m)
    return c
BULL = Image.open(BULL_PHOTO).convert("RGB").crop((0, 760, 960, 1300))           # ロゴと「CHANGE」を外した帯
BULL = ImageEnhance.Sharpness(BULL.resize((W, H), Image.LANCZOS)).enhance(1.4).convert("RGBA")
BULL_C = (205 * 2, (1010 - 760) * 2)                                            # ブルの位置（画面座標）

C_R1 = text_layer([("自宅のダーツ台で、", TEXT), [("実際に投げる。", LIME)]], 1060, 470, 80)
C_R2 = text_layer([[("刺さった一投を、", TEXT), ("記録する。", LIME)]], 120, 1000, 76)
NOTE_REAL = text_layer([("実写：自宅のダーツ台", MUTED)], 1840 - 290, 1040, 26)
NOTE_REAL2 = text_layer([("実写：自宅のダーツ台", (230, 230, 230))], 1840 - 290, 60, 26)
DUR_REAL = CUT + 1.45

# 唐川さんの判断（12/6）：画面下の注意書きは入れない
_EMPTY = Image.new("RGBA", (W, H), (0, 0, 0, 0))
NOTE_REAL = NOTE_REAL2 = f2.NOTE_R = f1.NOTE = _EMPTY

def scene_real(t):
    if t < CUT:
        f = BG.copy()
        i = min(len(THROW) - 1, int(t * FPS))
        p = throw_panel(THROW[i])
        s = 1 + 0.03 * t / CUT
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        lay.alpha_composite(p, TPOS)
        f.alpha_composite(scaled_about(lay, s, TPOS[0] + p.width / 2, H / 2))
        appear(f, C_R1, t, 0.1, dur=0.3)
        f.alpha_composite(NOTE_REAL)
        return f
    u = t - CUT
    s = lerp(1.14, 1.0, ease_out(u / 0.25)) * (1 + 0.04 * u / 1.45)
    f = scaled_about(BULL, s, BULL_C[0], BULL_C[1])
    sh = np.asarray(f).astype(np.float32)
    yy = np.linspace(0, 1, H)[:, None, None]
    sh[..., :3] *= (1 - 0.65 * np.clip((yy - 0.55) / 0.45, 0, 1))                  # 字幕の下地
    f = Image.fromarray(sh.astype(np.uint8), "RGBA")
    fl = 1 - ease_out(u / 0.18)
    if fl > 0:
        f.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(150 * fl))))
    ring(f, BULL_C[0], BULL_C[1], u, 0.0, r0=40, r1=330, dur=0.5, width=10)
    appear(f, C_R2, u, 0.25, dur=0.3)
    f.alpha_composite(NOTE_REAL2)
    return f

SCENES = [("title", f2.scene_title, 2.8), ("real", scene_real, DUR_REAL), ("rapid", f2.scene_r, f2.DUR_R),
          ("heat", f2.scene_h, f2.DUR_H), ("next", f2.scene_n, f2.DUR_N), ("end", f2.scene_e, 4.4)]
STARTS = np.cumsum([0] + [d for _, _, d in SCENES])
TOTAL = float(STARTS[-1])
NF = int(round(TOTAL * FPS))
XF = 0.22
CUT_HARD = {1, 3}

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

def build_audio():
    rng = np.random.default_rng(9)
    buf = np.zeros((int(TOTAL * SR) + SR, 2))
    tb = mt.audio_b(np.random.default_rng(11))[int(f2.TITLE_OFS / FPS * SR):]
    n = min(len(tb), int(STARTS[1] * SR + 0.25 * SR))
    fade = np.ones(n); fade[-int(0.25 * SR):] = np.linspace(1, 0, int(0.25 * SR))
    buf[:n] += tb[:n] * fade[:, None]
    # 実写：本物の音（着弾音つき）。ピークを合成音と揃える
    a = load_audio_src()
    a = a / (np.max(np.abs(a)) + 1e-9) * 1.0
    m = min(len(a), int(DUR_REAL * SR) + int(0.3 * SR))
    env_ = np.ones(m); env_[:int(0.05 * SR)] = np.linspace(0, 1, int(0.05 * SR)); env_[-int(0.3 * SR):] = np.linspace(1, 0, int(0.3 * SR))
    place(buf, a[:m] * env_[:, None], STARTS[1])
    place(buf, whoosh(rng, 0.35, 3000, 900, 0.35), STARTS[1] + (3.52 - SRC_T0), -0.4)        # 手を離れる瞬間
    r0 = STARTS[2]
    for j in range(24):
        if f2.THROWS[j] == "MISS":
            place(buf, whoosh(rng, 0.18, 3000, 1500, 0.25), r0 + f2.hit_time(j) - 0.05, 0.4)
        else:
            p = 1.0 + rng.uniform(-0.06, 0.06)
            place(buf, kaa_sig(rng, pitch=p, gain=0.55 + 0.1 * (j % 3)), r0 + f2.hit_time(j), (f2.HITS[j][0] / 228) * 0.6)
    for k in range(1, 8):
        place(buf, whoosh(rng, 0.16, 1800, 900, 0.12), r0 + f2.T0R + k * f2.RP - 0.07, 0.0)
    place(buf, kaa_sig(rng, pitch=0.8, gain=0.9), r0 + f2.T_Q1, 0.0)
    place(buf, whoosh(rng, 0.45, 3200, 600, 0.3), r0 + f2.T_MC - 0.05, 0.0)
    place(buf, chime(rng, 0.3), STARTS[3] + 0.75, 0.0)
    place(buf, whoosh(rng, 0.3, 2600, 800, 0.2), STARTS[4] - 0.08, 0.0)
    place(buf, chime(rng, 0.3), STARTS[4] + f2.HL_N, 0.1)
    place(buf, whoosh(rng, 0.3, 2600, 800, 0.2), STARTS[5] - 0.08, 0.0)
    place(buf, kaa_sig(rng, gain=1.0), STARTS[5] + f1.LAND6, 0.0)
    buf = buf[:int(TOTAL * SR)]
    buf = buf / np.max(np.abs(buf))
    return np.tanh(buf * 2.2) / np.tanh(2.2)

def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    want = sorted(set(int(x * FPS) for x in [1.2, STARTS[1] + 0.3, STARTS[1] + 0.9, STARTS[1] + CUT + 0.05,
                                             STARTS[1] + CUT + 0.9, STARTS[2] + 1.5, STARTS[2] + f2.T_Q2 + 0.4,
                                             STARTS[3] + 1.5, STARTS[4] + 2.0, STARTS[5] + 3.5]))
    if only == "keys":
        frames = {i: frame(i) for i in want}
    else:
        wav = os.path.join(OUT, "film3.wav")
        mt.write_wav(wav, build_audio())
        mp4 = os.path.join(OUT, "darts_training_lab_contest_v6.mp4")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
               "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "17",
               "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", mp4]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        frames = {}
        for i in range(NF):
            fr = frame(i)
            p.stdin.write(fr.tobytes())
            if i in want: frames[i] = fr
            if i % 90 == 0: print(i, "/", NF, flush=True)
        p.stdin.close(); p.wait()
        os.remove(wav)
    tw, cols = 640, 5
    th = tw * H // W
    sheet = Image.new("RGB", (tw * cols, (th + 36) * math.ceil(len(want) / cols)), (0, 0, 0))
    ds = ImageDraw.Draw(sheet)
    for j, i in enumerate(want):
        x, y = (j % cols) * tw, (j // cols) * (th + 36)
        sheet.paste(frames[i].resize((tw, th), Image.LANCZOS), (x, y + 36))
        ds.text((x + 8, y + 6), f"{i / FPS:.2f}s", font=ImageFont.truetype(mt.FONT_EN, 22), fill=(230, 230, 230))
    sheet.save(os.path.join(OUT, "film_v6_keyframes.png"))
    print("TOTAL", TOTAL, "starts", [round(float(x), 2) for x in STARTS])

if __name__ == "__main__":
    main()
