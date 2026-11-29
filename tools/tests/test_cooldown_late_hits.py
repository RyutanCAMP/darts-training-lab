"""200S hits that occurred during the round break must never score, even when
the browser delivers them after the break has ended (seen with iPhone + 200S).

Run: python tools/tests/test_cooldown_late_hits.py
"""
import pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]

# Dispatch a 200S keydown whose timeStamp says it happened `ago_ms` before now.
FIRE = """([code, key, agoMs]) => {
  const e = new KeyboardEvent('keydown', {code, key, bubbles: true, cancelable: true});
  if (agoMs) Object.defineProperty(e, 'timeStamp', {value: performance.now() - agoMs});
  document.dispatchEvent(e);
}"""


def darts(p):
    return p.evaluate("(JSON.parse(localStorage.getItem('dtl-data-v1'))?.active?.darts||[]).length")


def overlay(p):
    return p.evaluate("!document.getElementById('roundBreak').classList.contains('hidden')")


def ignored(p):
    return p.evaluate("document.getElementById('roundBreakIgnored').textContent")


def run(page_name):
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(**pw.devices['iPhone 13'])
        p = ctx.new_page()
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.goto((ROOT / page_name).as_uri())
        p.wait_for_timeout(600)
        p.evaluate("document.getElementById('board200sToggle') && (document.getElementById('board200sToggle').checked = true)")
        for _ in range(3):
            p.evaluate(FIRE, ['KeyA', 'a', 0])  # T10
            p.wait_for_timeout(250)
        assert darts(p) == 3 and overlay(p), 'round 1 should end with the break showing'

        # Live hit during the break: ignored and counted.
        p.evaluate(FIRE, ['KeyW', 'W', 0])
        assert darts(p) == 3, 'hit during break scored'
        assert ignored(p) == 'IGNORED 1', ignored(p)

        # End the break with CHANGE (Enter), then deliver a hit that happened
        # 300 ms earlier, i.e. still inside the break.
        p.wait_for_timeout(400)
        p.evaluate(FIRE, ['Enter', 'Enter', 0])
        assert not overlay(p)
        p.wait_for_timeout(250)
        p.evaluate(FIRE, ['KeyO', 'o', 300])
        assert darts(p) == 3, 'late-delivered hit from inside the break scored'

        # A real hit after the break scores normally.
        p.wait_for_timeout(250)
        p.evaluate(FIRE, ['KeyO', 'o', 0])
        assert darts(p) == 4, 'normal hit after the break did not score'

        # The counter resets for the next break.
        for _ in range(2):
            p.wait_for_timeout(250)
            p.evaluate(FIRE, ['KeyA', 'a', 0])
        assert darts(p) == 6 and overlay(p)
        assert ignored(p) == '', 'counter should reset on a new break'
        assert not errors, errors
        b.close()
    print(page_name, 'OK')


if __name__ == '__main__':
    for name in ('index.html', 'preview.html'):
        run(name)
    sys.exit(0)
