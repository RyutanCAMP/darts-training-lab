# 審査用アプリ（contest-video-handoff の ZIP）の画面を撮影する。カーソル・操作表示は映らない（ヘッドレス）。
# 使い方: python -X utf8 capture_app.py <解凍した darts-training-lab-contest フォルダ>
import os, sys, pathlib
from playwright.sync_api import sync_playwright

src = pathlib.Path(sys.argv[1]).resolve()
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots")
os.makedirs(OUT, exist_ok=True)
url = src.joinpath("index.html").as_uri()

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1.5)
    def shot(name, full=True):
        pg.wait_for_timeout(500)
        pg.screenshot(path=os.path.join(OUT, name + ".png"), full_page=full)
        print("shot", name, pg.evaluate("location.hash"), pg.evaluate("document.body.scrollHeight"))
    pg.goto(url); shot("01_home")
    pg.goto(url + "#sample"); shot("02_sample_result")
    pg.goto(url + "#sample-heat"); shot("03_sample_heat")
    pg.goto(url + "#play"); shot("04_play_empty")
    pg.select_option("#ring", index=0)
    opts = pg.eval_on_selector_all("#ring option", "els => els.map(e => [e.value, e.textContent])")
    print("ring options", opts)
    pg.select_option("#number", "20")
    pg.click("#picker button[type=submit]")
    shot("05_play_s20")
    b.close()
