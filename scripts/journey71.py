"""CI-only end-to-end test of the static demo. Never connects to a live model."""
import json,time,threading,os
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'recording'
def check():
    OUT.mkdir(exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT/'docs')))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/desk7.html'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        mob=browser.new_page(viewport={'width':390,'height':844},locale='zh-CN')
        for key,anchor in [('case','#trial'),('trace','#phase'),('eye','#photo'),('board','#days71'),('bench','#volunteer'),('cards','#query')]:
            mob.goto(url+'#'+key)
            mob.locator(anchor).wait_for()
            if key=='eye':
                expect(mob.locator('#prediction')).to_contain_text('核分类器',timeout=20000)
            assert mob.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),key
        for name,anchor in [('lab8','#select option'),('timing8','#begin')]:
            mob.goto(url.replace('desk7',name))
            mob.locator(anchor).first.wait_for(state='attached')
            assert mob.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),name
        for _ in range(2):
            mob.locator('#begin').click()
            for step in range(6):
                title=mob.locator('#step').inner_text()
                mob.locator('#task button').first.click()
                if mob.locator('#step').inner_text()==title:mob.locator('#task button').last.click()
        expect(mob.locator('#score')).to_contain_text('有效配对 1 组')
        mob.goto(url+'#case')
        mob.locator('#add').click()
        mob.locator('#dialogBody summary').first.click()
        mob.locator('#photo8').set_input_files(ROOT/'docs/steel6-0.jpg')
        expect(mob.locator('#photoRef8')).to_contain_text('拒绝定类',timeout=20000)
        assert mob.locator('#photoRef8').get_attribute('data-record') is None
        import hashlib
        sample=ROOT/'docs/steel6-1.jpg'
        mob.locator('#photo8').set_input_files(sample)
        expect(mob.locator('#photoRef8')).to_contain_text('候选',timeout=20000)
        data=mob.locator('#photoRef8').get_attribute('data-record')
        assert json.loads(data)['digest']==hashlib.sha256(sample.read_bytes()).hexdigest()
        mob.locator('#maint8').select_option('open')
        mob.locator('#check').click()
        expect(mob.locator('#preview')).to_contain_text('设备维保未验收')
        mob.goto(url.replace('desk7','check81'))
        expect(mob.locator('#after')).to_contain_text('断股')
        mob.locator('.sample').nth(1).click()
        expect(mob.locator('#judgment')).to_contain_text('漏检')
        mob.locator('#three').click()
        expect(mob.locator('#detail')).to_contain_text('35 套')
        assert mob.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        mob.goto(url.replace('desk7','compare9'))
        mob.locator('#edge').click()
        expect(mob.locator('#status')).to_contain_text('触限')
        for k in range(5):
            mob.locator(f'[data-k="{k}"]').click()
            assert mob.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        mob.close()
        size=dict(width=1440,height=810)
        ctx=browser.new_context(viewport=size,record_video_dir=OUT,record_video_size=size,locale='zh-CN',timezone_id='Asia/Shanghai')
        start=time.monotonic();p=ctx.new_page();errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_default_timeout(6000)
        p.goto(url)
        p.locator('#trial').wait_for()
        p.evaluate("""() => {
            let marker=document.createElement('div');
            marker.style.cssText='position:fixed;z-index:5000;width:26px;height:26px;border:3px solid #b8192d;border-radius:100%;background:#db1a2822;pointer-events:none;transform:translate(-50%,-50%);left:-50px';
            document.body.append(marker);
            document.addEventListener('pointermove',e=>{
              (document.querySelector('dialog[open]')||document.body).append(marker);
              marker.style.left=e.clientX+'px';marker.style.top=e.clientY+'px'
            });
        }""")
        def pause(ms):p.wait_for_timeout(ms)
        def tap(selector):
            l=p.locator(selector)
            l.scroll_into_view_if_needed()
            b=l.bounding_box()
            p.mouse.move(b['x']+b['width']*.5,b['y']+b['height']*.5,steps=14)
            pause(130);l.click();pause(230)
        cuts=[]
        def mark(name):
            cuts.append([name,round(time.monotonic()-start,3)])
            print(cuts[-1],flush=True)
        mark('首检疑点')
        pause(1700);tap('#trial');pause(1500);tap('#close')
        mark('导入原表')
        tap('#add');tap('#sheet71')
        p.locator('#source71').set_input_files(ROOT/'docs/input5.jpg')
        expect(p.locator('#loaded71')).to_contain_text('原件一致')
        pause(1500)
        mark('图片双读')
        tap('#stage1');pause(1700);tap('#nextStep');pause(1300)
        mark('分工核验')
        tap('#stage0');pause(850);tap('#stage3');pause(1400)
        mark('反证试验')
        tap('#stage4');pause(1500);p.screenshot(path=OUT/'evidence.png');tap('#pick1')
        expect(p.locator('#phase')).to_contain_text('补写取证')
        pause(1300);tap('#nextStep');pause(1100)
        mark('一微米')
        tap('#nav a[href="#case"]');tap('#trial');tap('#recalc')
        expect(p.locator('#result')).to_contain_text('超出 1 μm')
        pause(1600)
        mark('边界值')
        tap('#edge');expect(p.locator('#result')).to_contain_text('恰在边界')
        pause(1200);tap('#close')
        mark('报告起草')
        tap('#nav a[href="#trace"]');tap('#stage5');pause(1000)
        p.mouse.wheel(0,270);pause(1300)
        mark('独立审核')
        tap('#stage6');pause(1500);tap('#stage7');pause(1300)
        mark('首次复测')
        tap('#nav a[href="#case"]');tap('#walk');pause(450);tap('#action');tap('#do');tap('#action');pause(550);tap('#do')
        expect(p.locator('#archive')).to_be_disabled()
        mark('拦截与退回')
        p.locator('#archive').scroll_into_view_if_needed();pause(1200)
        tap('#action');tap('#do');tap('#action');pause(550)
        mark('补证归档')
        tap('#do');expect(p.locator('#archive')).to_be_enabled()
        tap('#archive');tap('#do')
        expect(p.locator('main')).to_contain_text('复核完成')
        tap('#rep');pause(1250)
        mark('工位看板')
        tap('#nav a[href="#board"]');pause(1350);p.mouse.wheel(0,520);pause(1000)
        mark('实测结果')
        p.goto(url.replace('desk7','lab8'))
        expect(p.locator('#bench')).to_contain_text('逐段核查')
        expect(p.locator('#conflict')).to_contain_text('高 1 μm')
        pause(1650);tap('#align');pause(1850)
        expect(p.locator('#conflict')).to_contain_text('超差仍在')
        p.goto(url.replace('desk7','check81'))
        expect(p.locator('#after')).to_contain_text('断股')
        pause(1200);p.screenshot(path=OUT/'wire.png');pause(1700)
        mark('回本门槛')
        p.goto(url+'#board');p.locator('#vol').scroll_into_view_if_needed()
        expect(p.locator('#roi')).to_contain_text('2.63')
        pause(1300);p.locator('#vol').fill('300');pause(1600)
        p.goto(url+'#case');p.locator('#trial').wait_for();pause(1100)
        mark('end')
        assert not errors,errors
        v=p.video
        ctx.close()
        Path(v.path()).rename(OUT/'journey.webm')
        (OUT/'cuts.json').write_text(json.dumps(cuts,ensure_ascii=False),'utf8')
        browser.close()
    server.shutdown()
if __name__=='__main__':check()
