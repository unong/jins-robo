"""로봇 기지 공부방 전체 흐름 테스트 (Claude API 와 음성 인식은 가짜 응답으로 대신함)

실행: 저장소 폴더에서 `python3 -m http.server 8765` 를 띄운 뒤 `python3 tests/e2e.py`
필요: pip install playwright && playwright install chromium  (또는 CHROME 환경 변수에 크롬 경로)
"""
import asyncio, json, re, sys, base64, io, os, tempfile
from playwright.async_api import async_playwright
APP=os.environ.get('APP_URL','http://localhost:8765/index.html')
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'shots')
import os; os.makedirs(OUT, exist_ok=True)
errors=[]; calls=[]
def reply(text):
    return {'id':'m','type':'message','role':'assistant','content':[{'type':'text','text':text}],'usage':{'input_tokens':120,'output_tokens':40}}
async def handle(route):
    req=route.request
    body=json.loads(req.post_data or '{}'); calls.append(body)
    h=req.headers
    assert h.get('anthropic-dangerous-direct-browser-access')=='true', 'missing cors header'
    system=body.get('system','')
    if '퀴즈 출제자' in system:
        cards=json.loads(body['messages'][0]['content'].split('\n',1)[1])
        items=[{'cardId':c['cardId'],'question':f"'{c['topic']}'의 뜻으로 알맞은 것은?",'choices':[c['summary'],'아주 빠르다는 뜻','배가 고프다는 뜻','잠이 온다는 뜻'],'answer':0,'explain':c['summary']} for c in cards]
        t='여기 퀴즈야!\n'+json.dumps(items,ensure_ascii=False)
    elif '그만하기로' in system:
        t=json.dumps({'topic':'달의 모양','summary':'달은 햇빛을 받는 부분이 날마다 달라 보여서 모양이 바뀌어 보여요.','kind':'과학','example':'','closing':'괜찮아! 달은 햇빛을 받는 부분이 달라져서 모양이 바뀌어 보이는 거야. 퀴즈에서 또 만나자!'},ensure_ascii=False)
    elif '알아냈어요" 버튼' in system:
        tr=body['messages'][0]['content'][-1]['text']
        ok='우연' in tr
        t=json.dumps({'understood':ok,'topic':'공교롭다' if '공교' in tr else '달의 모양','summary':'생각하지 못했는데 우연히 딱 겹친다는 뜻이에요.' if '공교' in tr else '햇빛 받는 부분이 달라 보여서 모양이 바뀌어 보여요.','kind':'낱말' if '공교' in tr else '과학','example':'','reply':'우연히 겹친다는 걸 네 말로 잘 설명했어!' if ok else '괜찮아! 정답은 햇빛 받는 부분이 달라 보이기 때문이야. 퀴즈에서 또 만나자!'},ensure_ascii=False)
    elif '연결 확인' in json.dumps(body['messages'],ensure_ascii=False):
        t='연결 성공!'
    else:
        msgs=body['messages']; last=msgs[-1]['content'][-1]['text']
        first=msgs[0]['content'][-1]['text']
        has_img=any(b.get('type')=='image' for m in msgs for b in m['content'])
        if '내 생각에는' in last:
            topic='공교롭다' if '공교' in first else ('7 × 8' if '7' in first else '사진 문제')
            kind='낱말' if '공교' in first else '수학'
            t=f"와, 정확해! 네 말로 아주 잘 설명했어 🎉\n<learned>{json.dumps({'topic':topic,'summary':'생각하지 못했는데 우연히 딱 겹친다는 뜻이에요.' if kind=='낱말' else '7을 8번 더하면 56이 돼요.','kind':kind,'example':'공교롭게도 소풍날 비가 왔다.' if kind=='낱말' else ''},ensure_ascii=False)}</learned>"
        elif '모르겠' in last:
            t='괜찮아! 힌트를 줄게. "공교롭게도 소풍날 비가 왔다" 이 문장을 읽으면 기분이 어때?'
        else:
            t=('사진 잘 받았어! 문제를 먼저 소리 내서 읽어 볼래?' if has_img else '좋은 질문이야! 그 낱말을 어디서 봤어? 어떤 문장이랑 같이 있었는지 기억나?')
    await route.fulfill(status=200, content_type='application/json', body=json.dumps(reply(t),ensure_ascii=False), headers={'access-control-allow-origin':'*'})

def png_bytes():
    # tiny generated image via raw PNG (solid color)
    import zlib, struct
    w,h=60,80
    raw=b''.join(b'\x00'+bytes([255,140,30])*w for _ in range(h))
    def chunk(t,d): return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
IMG=os.path.join(tempfile.gettempdir(),'robot_test.png'); open(IMG,'wb').write(png_bytes())
def png_wide():
    import zlib, struct
    w,h=160,80
    raw=b''.join(b'\x00'+bytes([40,90,220])*w for _ in range(h))
    def chunk(t,d): return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
WIDE=os.path.join(tempfile.gettempdir(),'robot_wide.png'); open(WIDE,'wb').write(png_wide())
FAKE_SR='''(()=>{class F{constructor(){window.__srMade=(window.__srMade||0)+1;this.n=window.__srMade}
start(){this._t=setTimeout(()=>{this.onresult&&this.onresult({resultIndex:0,results:[Object.assign([{transcript:'말'+this.n}],{isFinal:true})]});setTimeout(()=>this.onend&&this.onend(),30)},80)}
stop(){clearTimeout(this._t);setTimeout(()=>this.onend&&this.onend(),10)}}
window.webkitSpeechRecognition=F;window.SpeechRecognition=F})();'''

async def pin(page, code='1234'):
    for d in code:
        await page.click(f'#modal [data-act=pin][data-d="{d}"]')
    await page.wait_for_timeout(250)

async def close_celes(page, max_n=12):
    n=0
    for _ in range(max_n):
        await page.wait_for_timeout(200)
        btn=page.locator('#modal [data-act=celeOk], #modal [data-act=celeRobotOk]')
        if await btn.count()==0: break
        await btn.first.click(); n+=1
    return n

async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        ctx=await b.new_context(viewport={'width':1180,'height':820}, device_scale_factor=1, has_touch=True)
        page=await ctx.new_page()
        await page.add_init_script(FAKE_SR)
        page.on('pageerror', lambda e: errors.append('pageerror: '+str(e)))
        page.on('console', lambda m: errors.append('console: '+m.text) if m.type=='error' and 'fonts.g' not in m.text else None)
        await page.route('https://api.anthropic.com/**', handle)
        await page.route('https://fonts.googleapis.com/**', lambda r: r.abort())
        await page.goto(APP); await page.wait_for_timeout(500)
        await page.screenshot(path=f'{OUT}/01_first_run.png')
        # parent setup
        await page.click('#lockBtn'); await pin(page); await pin(page)
        await page.wait_for_selector('text=부모 모드')
        await page.fill('#sName','민준'); await page.press('#sName','Tab')
        await page.fill('#keyIn','sk-ant-test'); await page.press('#keyIn','Tab')
        await page.click('[data-act=testApi]'); await page.wait_for_timeout(400)
        print('test api:', await page.inner_text('#testOut'))
        await page.screenshot(path=f'{OUT}/02_parent_settings.png', full_page=True)
        await page.click('[data-act=ptab][data-t=goal]'); await page.click('[data-act=goalNew]')
        await page.fill('#gTitle','구구단 7단 완벽하게 외우기'); await page.fill('#gReward','미니카 한 대'); await page.fill('#gTarget','2')
        await page.fill('#gTasks','구구단 7단 3번 읽기\n7단 문제 5개 풀기')
        async with page.expect_file_chooser() as fc:
            await page.click('[data-act=goalPhoto]')
        await (await fc.value).set_files(IMG); await page.wait_for_timeout(500)
        print('draft kept after photo:', await page.input_value('#gTitle'), '| photo shown:', await page.locator('.gAdmin img.gift').count())
        await page.click('[data-act=goalSave]')
        await page.screenshot(path=f'{OUT}/03_parent_goal.png', full_page=True)
        await page.click('[data-act=ptab][data-t=hw]')
        await page.fill('#hwText','수학익힘책 24~25쪽\n받아쓰기 5급 연습\n책 한 권 읽기')
        await page.click('[data-act=hwAdd]')
        await page.screenshot(path=f'{OUT}/04_parent_hw.png', full_page=True)
        await page.click('[data-act=lock] >> nth=1') if await page.locator('[data-act=lock]').count()>1 else await page.click('#lockBtn')
        await page.wait_for_timeout(300)
        await page.screenshot(path=f'{OUT}/05_today.png')
        # parent confirm one homework
        await page.click('[data-act=proofParent] >> nth=2'); await pin(page)
        await page.wait_for_timeout(300)
        await page.screenshot(path=f'{OUT}/06_cele_part.png')
        print('celes closed', await close_celes(page))
        # photo proof for goal task
        async with page.expect_file_chooser() as fc:
            await page.click('[data-act=proofPhoto] >> nth=0')
        await (await fc.value).set_files(IMG)
        await page.wait_for_timeout(700)
        print('celes closed', await close_celes(page))
        # bulk confirm rest
        await page.click('[data-act=bulkParent]'); await pin(page)
        await page.click('#modal [data-act=bulkAll]')
        await page.screenshot(path=f'{OUT}/07_bulk.png')
        await page.click('#modal [data-act=bulkOk]'); await page.wait_for_timeout(400)
        await page.screenshot(path=f'{OUT}/08_cele_multi.png')
        print('celes closed', await close_celes(page))
        await page.screenshot(path=f'{OUT}/09_today_done.png', full_page=True)
        print('stickers after missions:', await page.inner_text('#stickerCount'))
        # ask flow x3
        await page.click('.tabs [data-tab=ask]'); await page.wait_for_timeout(200)
        await page.screenshot(path=f'{OUT}/10_ask_welcome.png')
        for i,q in enumerate(["'공교롭다'가 무슨 뜻이야?","7 × 8은 왜 56이야?","'공교롭다'가 무슨 뜻이야?"]):
            if i>0: await page.click('#msgs [data-act=newQ]')
            await page.fill('#askInput', q); await page.click('.composer .send')
            await page.wait_for_selector('#quick [data-act=quick]')
            await page.click('#quick [data-act=quick] >> nth=0'); await page.wait_for_selector('#quick [data-act=finish]')
            if i==0: await page.screenshot(path=f'{OUT}/11_ask_convo.png')
            await page.fill('#askInput','내 생각에는 ')
            await page.type('#askInput','우연히 겹친 거야'); await page.press('#askInput','Enter')
            await page.wait_for_timeout(500)
            if i==0: await page.screenshot(path=f'{OUT}/12_cele_card.png')
            print('celes closed', await close_celes(page))
        await page.screenshot(path=f'{OUT}/13_ask_learned.png')
        await page.click('#msgs [data-act=newQ]')
        await page.click('#micBtn'); await page.wait_for_timeout(900)
        v1=await page.input_value('#askInput'); hint=await page.locator('#micHint:not([hidden])').count()
        await page.screenshot(path=f'{OUT}/13b_mic_listening.png')
        await page.click('#micBtn', force=True); await page.wait_for_timeout(500)
        v2=await page.input_value('#askInput'); await page.wait_for_timeout(500); v3=await page.input_value('#askInput')
        print('mic listening text:', repr(v1), 'hint shown:', hint, '| after stop stable:', v2==v3, 'btn:', await page.inner_text('#micBtn'))
        await page.fill('#askInput','')
        # ✅ 알아냈어요: 설명을 쓰고 누르면 스스로 알아냄
        await page.fill('#askInput', "'공교롭다'가 무슨 뜻이야?"); await page.click('.composer .send')
        await page.wait_for_selector('#quick [data-act=finish]')
        await page.fill('#askInput','우연히 딱 겹친 거야'); await page.click('#quick [data-act=finish]')
        await page.wait_for_timeout(700); fin1=await page.locator('#msgs .endBan.good').count()
        await page.screenshot(path=f'{OUT}/13c_finish_learned.png')
        await close_celes(page)
        # 설명 없이 바로 누르면 같이 알아봄으로 끝남
        await page.click('#msgs [data-act=newQ]')
        await page.fill('#askInput', '달은 왜 모양이 바뀌어?'); await page.click('.composer .send')
        await page.wait_for_selector('#quick [data-act=finish]')
        await page.click('#quick [data-act=finish]'); await page.wait_for_timeout(700)
        fin2=await page.locator('#msgs .endBan:not(.good)').count()
        print('finish with explanation -> learned:', fin1==1, '| finish without -> stopped:', fin2==1)
        await close_celes(page)
        await page.click('#msgs [data-act=newQ]')
        # photo question + quit
        async with page.expect_file_chooser() as fc:
            await page.click('.composer [data-act=askPhoto]')
        await (await fc.value).set_files(IMG); await page.wait_for_timeout(400)
        await page.click('.composer .send'); await page.wait_for_selector('#quick [data-act=quit]')
        await page.click('#quick [data-act=quit]'); await page.wait_for_timeout(500)
        await page.screenshot(path=f'{OUT}/14_ask_quit.png')
        # dex
        await page.click('.tabs [data-tab=dex]'); await page.wait_for_timeout(200)
        await page.screenshot(path=f'{OUT}/15_dex.png')
        await page.click('.cards [data-act=card] >> nth=0'); await page.wait_for_timeout(200)
        await page.screenshot(path=f'{OUT}/16_card_modal.png'); await page.click('#modal [data-act=modalClose]')
        # quiz
        await page.click('.tabs [data-tab=quiz]'); await page.wait_for_timeout(200)
        await page.screenshot(path=f'{OUT}/17_quiz_home.png')
        await page.click('[data-act=quizMake]'); await page.wait_for_selector('.choice')
        await page.screenshot(path=f'{OUT}/18_quiz_q.png')
        n=0
        while await page.locator('[data-act=quizChoose]').count():
            # pick wrong for first, right otherwise
            choices=await page.locator('.choice span').all_inner_texts()
            idx=0
            if n==0: idx=[i for i,c in enumerate(choices) if '빠르다' in c][0]
            else: idx=[i for i,c in enumerate(choices) if '빠르다' not in c and '고프다' not in c and '잠이' not in c][0]
            await page.click(f'[data-act=quizChoose][data-i="{idx}"]')
            if n==0: await page.screenshot(path=f'{OUT}/19_quiz_fb.png')
            await page.click('[data-act=quizNext]'); n+=1
            await page.wait_for_timeout(150)
            if await page.locator('#modal:not(.hidden)').count(): break
        print('quiz answered', n)
        print('celes closed', await close_celes(page))
        await page.screenshot(path=f'{OUT}/20_quiz_result.png', full_page=True)
        await page.click('[data-act=quizPractice]'); await page.wait_for_selector('.choice')
        choices=await page.locator('.choice span').all_inner_texts()
        idx=[i for i,c in enumerate(choices) if '빠르다' not in c and '고프다' not in c and '잠이' not in c][0]
        await page.click(f'[data-act=quizChoose][data-i="{idx}"]'); await page.click('[data-act=quizNext]')
        # give stickers to complete robot
        await page.click('#lockBtn'); await pin(page)
        await page.click('[data-act=ptab][data-t=rec]')
        st=int(await page.inner_text('#stickerCount'))
        print('stickers now', st)
        await page.screenshot(path=f'{OUT}/21_parent_rec.png', full_page=True)
        await page.click('[data-act=convoView]:has-text("달은 왜")')
        await page.screenshot(path=f'{OUT}/21b_approve.png')
        await page.click('#modal [data-act=approveCard]'); await page.wait_for_timeout(400)
        await close_celes(page,3)
        print('after approve:', await page.locator('[data-act=convoView]:has-text("달은 왜") small').inner_text())
        st=int(await page.inner_text('#stickerCount'))
        for _ in range(max(0,12-st)):
            await page.click('[data-act=stAdj][data-n="1"]'); await page.wait_for_timeout(80)
            await close_celes(page,3)
        await page.wait_for_timeout(300)
        await page.screenshot(path=f'{OUT}/22_robot_done.png')
        if await page.locator('#rName').count():
            await page.fill('#rName','민준 번개호')
        await close_celes(page)
        # robot image upload
        await page.click('[data-act=ptab][data-t=robot]')
        await page.select_option('#upPieces','16'); await page.wait_for_timeout(200)
        async with page.expect_file_chooser() as fc:
            await page.click('[data-act=robotUpload]')
        await (await fc.value).set_files(WIDE); await page.wait_for_timeout(500)
        print('queued pieces:', await page.eval_on_selector('.qi select','e=>e.value'))
        await page.click('[data-act=robotApply] >> nth=0'); await page.wait_for_timeout(300)
        await page.screenshot(path=f'{OUT}/23_parent_robot.png', full_page=True)
        await page.click('#lockBtn'); await page.wait_for_timeout(300)
        await page.click('.tabs [data-tab=hangar]'); await page.wait_for_timeout(300)
        await page.screenshot(path=f'{OUT}/24_hangar.png', full_page=True)
        await page.click('.tabs [data-tab=today]'); await page.wait_for_timeout(300)
        await page.screenshot(path=f'{OUT}/25_today_puzzle.png')
        print('tiles:', await page.locator('.stage .tile').count(), 'cols:', await page.eval_on_selector('.stage .tiles','e=>getComputedStyle(e).gridTemplateColumns.split(" ").length'), 'progress text:', await page.inner_text('.prog'))
        await page.click('.tabs [data-tab=today]')
        # reload persistence
        await page.reload(); await page.wait_for_timeout(700)
        print('after reload stickers', await page.inner_text('#stickerCount'), 'cards', await page.evaluate("document.title"))
        # portrait
        await page.set_viewport_size({'width':820,'height':1180}); await page.wait_for_timeout(300)
        await page.screenshot(path=f'{OUT}/26_portrait_today.png')
        await page.click('.tabs [data-tab=ask]'); await page.wait_for_timeout(300)
        await page.screenshot(path=f'{OUT}/27_portrait_ask.png')
        await page.set_viewport_size({'width':390,'height':844}); await page.wait_for_timeout(300)
        await page.click('.tabs [data-tab=today]'); await page.wait_for_timeout(300)
        await page.screenshot(path=f'{OUT}/28_phone_today.png', full_page=True)
        sw=await page.evaluate('document.documentElement.scrollWidth')
        print('phone scrollWidth', sw)
        print('API calls:', len(calls), 'models:', set(c.get('model') for c in calls))
        await b.close()
    print('ERRORS:', errors if errors else 'none')
asyncio.run(main())
