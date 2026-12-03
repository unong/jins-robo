"""집중 타이머 테스트 — 브라우저 시계를 앞으로 돌려 10분짜리 타이머를 몇 초 만에 확인한다.

실행: 저장소 폴더에서 `python3 -m http.server 8765` 를 띄운 뒤 `python3 tests/focus_e2e.py`
"""
import asyncio, os
from playwright.async_api import async_playwright

APP = os.environ.get('APP_URL', 'http://localhost:8765/index.html')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots')
os.makedirs(OUT, exist_ok=True)
errors = []


async def pin(page, code='1234'):
    for d in code:
        await page.click(f'#modal [data-act=pin][data-d="{d}"]')
    await page.wait_for_timeout(300)


async def close_celes(page):
    for _ in range(8):
        await page.wait_for_timeout(250)
        btn = page.locator('#modal [data-act=celeOk], #modal [data-act=celeRobotOk]')
        if await btn.count() == 0:
            break
        await btn.first.click()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        ctx = await b.new_context(viewport={'width': 1180, 'height': 820}, has_touch=True)
        page = await ctx.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        await page.route('https://fonts.googleapis.com/**', lambda r: r.abort())
        await page.clock.install()
        await page.goto(APP)
        await page.wait_for_timeout(500)

        # 부모: 비밀번호 만들고 숙제 2개 등록
        await page.click('#lockBtn'); await pin(page); await pin(page)
        await page.click('[data-act=ptab][data-t=hw]')
        await page.fill('#hwText', '수학익힘책 24~25쪽\n받아쓰기 연습')
        await page.click('[data-act=hwAdd]')
        await page.click('#lockBtn'); await page.wait_for_timeout(300)

        # 타이머 열기 → 10분 고르기
        await page.click('[data-act=focusOpen] >> nth=0')
        opts = await page.locator('#focus .fOpt').all_inner_texts()
        await page.screenshot(path=f'{OUT}/f1_pick.png')
        await page.click('#focus [data-act=focusStart][data-min="10"]')
        await page.wait_for_timeout(700)
        t0 = await page.inner_text('#fTime')
        bubble0 = await page.inner_text('#fBubble')

        # 3분 지남
        await page.clock.fast_forward('03:00'); await page.wait_for_timeout(700)
        t1 = await page.inner_text('#fTime')
        car1 = await page.eval_on_selector('#fCar', 'e=>e.style.transform')
        await page.screenshot(path=f'{OUT}/f2_running.png')

        # 쉬는 동안에는 시간이 멈춰야 함
        await page.click('#fPause'); await page.clock.fast_forward('04:00'); await page.wait_for_timeout(600)
        t2 = await page.inner_text('#fTime')
        await page.click('#fPause'); await page.wait_for_timeout(300)

        # 절반 지점 응원 문구
        await page.clock.fast_forward('02:10'); await page.wait_for_timeout(700)
        bubble_half = await page.inner_text('#fBubble')

        # 끝까지
        await page.clock.fast_forward('05:00'); await page.wait_for_timeout(900)
        done_title = await page.inner_text('#focus h1')
        await page.screenshot(path=f'{OUT}/f3_done.png')

        # 끝난 화면에서 어른 확인 → 스티커
        await page.click('#focus [data-act=focusProofParent]'); await pin(page)
        await close_celes(page)
        stickers = await page.inner_text('#stickerCount')
        focus_tag = await page.locator('.mHead .tag').first.inner_text()
        await page.screenshot(path=f'{OUT}/f4_today_after.png')

        # 두 번째 숙제: 중간에 그만두기 (두 번 눌러야 멈춤)
        await page.click('[data-act=focusOpen] >> nth=0')
        await page.click('#focus [data-act=focusStart][data-min="15"]'); await page.wait_for_timeout(400)
        await page.clock.fast_forward('04:00'); await page.wait_for_timeout(500)
        await page.click('#fStop'); first_tap_hidden = await page.locator('#focus.hidden').count()
        await page.click('#fStop'); await page.wait_for_timeout(400)
        hidden_after = await page.locator('#focus.hidden').count()

        # 진행 중에 앱을 다시 열어도 이어지는지
        await page.click('[data-act=focusOpen] >> nth=0')
        await page.click('#focus [data-act=focusStart][data-min="20"]'); await page.wait_for_timeout(400)
        await page.reload(); await page.wait_for_timeout(800)
        resumed = await page.locator('#focus:not(.hidden) #fTime').count()
        await page.click('#fStop'); await page.click('#fStop'); await page.wait_for_timeout(300)

        # 타이머 중 질문하러 가기: 작은 버튼으로 접히고 시간은 계속 흐름
        await page.click('[data-act=focusOpen] >> nth=0')
        await page.click('#focus [data-act=focusStart][data-min="10"]'); await page.wait_for_timeout(400)
        await page.click('#focus [data-act=focusAsk]'); await page.wait_for_timeout(400)
        on_ask = await page.locator('#msgs').count()
        chip1 = await page.inner_text('#fMini')
        await page.clock.fast_forward('02:00'); await page.wait_for_timeout(700)
        chip2 = await page.inner_text('#fMini')
        await page.screenshot(path=f'{OUT}/f6_ask_with_chip.png')
        await page.click('#fMini'); await page.wait_for_timeout(400)
        back_time = await page.inner_text('#fTime')
        await page.click('#focus [data-act=focusAsk]'); await page.wait_for_timeout(300)
        await page.clock.fast_forward('09:00'); await page.wait_for_timeout(800)
        chip3 = await page.inner_text('#fMini'); chip_done = await page.locator('#fMini.done').count()
        await page.screenshot(path=f'{OUT}/f7_done_chip.png')
        await page.click('#fMini'); await page.wait_for_timeout(400)
        done2 = await page.inner_text('#focus h1')
        await page.click('#focus [data-act=focusClose]'); await page.wait_for_timeout(300)
        chip_gone = await page.locator('#fMini.hidden').count()
        print('ask from timer:', on_ask == 1, '|', chip1, '->', chip2, '| back on timer:', back_time)
        print('finish while asking:', chip3, chip_done == 1, done2, '| chip hidden after close:', chip_gone == 1)

        # 부모 기록에 남는지
        await page.click('#lockBtn'); await pin(page)
        await page.click('[data-act=ptab][data-t=rec]')
        log_rows = await page.locator('.panel:has(h2:text("집중 기록")) .pRow').count()
        await page.screenshot(path=f'{OUT}/f5_parent_log.png', full_page=True)

        print('options:', opts)
        print('start:', t0, '| bubble:', bubble0)
        print('after 3min:', t1, '| car:', car1)
        print('paused 4min:', t2, '(should equal after-3min)')
        print('half bubble:', bubble_half)
        print('done screen:', done_title, '| stickers:', stickers, '| today tag:', focus_tag)
        print('stop needs two taps:', first_tap_hidden == 0 and hidden_after == 1)
        print('resumed after reload:', resumed == 1)
        print('log rows:', log_rows)
        await b.close()
    print('ERRORS:', errors or 'none')

asyncio.run(main())
