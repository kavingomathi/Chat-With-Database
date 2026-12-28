"""Record a fresh Edge tab against the running local app."""
import subprocess
import sys
from imageio_ffmpeg import get_ffmpeg_exe
from playwright.sync_api import sync_playwright
from samples import QUESTIONS

SIZE = dict(width=1280, height=720)
smoke = '--smoke' in sys.argv
cases = [('How many orders did Kumar place?', 'Which Kumar'),
         ("What is Priya's email address?", 'unavailable'),
         ('Delete all cancelled orders.', 'read-only'),
         ('And for Salem?', 'measure')] if smoke else [
             (QUESTIONS[0], '57'), (QUESTIONS[1], '31'), (QUESTIONS[3], '142'),
             ('Delete all cancelled orders.', 'read-only')]

with sync_playwright() as p:
    browser = p.chromium.launch(channel='msedge', headless=True)
    context = browser.new_context(viewport=SIZE, record_video_dir='.capture',
                                  record_video_size=SIZE)
    page = context.new_page()
    page.goto('http://127.0.0.1:8501/')
    page.wait_for_timeout(500 if smoke else 3000)
    for n, (question, expected) in enumerate(cases):
        if n == 2 or (smoke and n):
            page.get_by_text('New chat').click()
            page.wait_for_load_state()
        box = page.get_by_role('textbox')
        box.press_sequentially(question, delay=5 if smoke else 75)
        box.press('Enter')
        page.wait_for_selector('input:enabled', timeout=260000)
        card = page.locator('article').last
        print(card.inner_text(), flush=True)
        assert expected in card.locator('strong').inner_text()
        if not smoke and n < 3:
            assert card.locator('pre').is_visible() and card.locator('table').is_visible()
        page.wait_for_timeout(500 if smoke else [14000, 13000, 18000, 9000][n])
    context.close()
    video = page.video.path()
    browser.close()

target = '.capture/smoke.mp4' if smoke else 'demo.mp4'
ffmpeg = get_ffmpeg_exe()
subprocess.run([ffmpeg, '-loglevel', 'error', '-y', '-i', str(video), '-c:v',
                'libx264', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', target], check=True)
subprocess.run([ffmpeg, '-i', target, '-f', 'null', '-'], check=True)
