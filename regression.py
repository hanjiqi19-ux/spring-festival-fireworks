from playwright.sync_api import sync_playwright
from pathlib import Path
from datetime import datetime,timezone
import email.utils as mail
import math, time, os
html=Path('index.html').read_text()
url=Path('index.html').absolute().as_uri()
target=1798732800000
assert datetime.fromtimestamp(target/1000,timezone.utc).isoformat().startswith('2026-12-31T16:00')
errors=[]
def setup(t,tz='Asia/Shanghai',site=None,server=None):
 p=b.new_page(timezone_id=tz,viewport={'width':900,'height':620})
 p.set_default_timeout(4000)
 p.on('pageerror',lambda err:errors.append(str(err)))
 p.on('console',lambda m:errors.append(m.text[:200]) if m.type=='error' else None)
 fix(p,t)
 if site:
  def handler(route):
   if route.request.method=='HEAD':
    if server is None:route.fulfill(status=200,headers={'date':'invalid'})
    else:route.fulfill(status=200,headers={'Date':mail.formatdate(server/1000,usegmt=True),'Age':'0'})
   else:route.fulfill(status=200,content_type='text/html',body=html)
  p.route('**/*',handler)
 p.goto(site or url)
 p.wait_for_function('ready && painting.complete')
 return p
def fix(p,t):
 p.clock.set_fixed_time(datetime.fromtimestamp((target+t)/1000,timezone.utc))
def state(p):
 return p.evaluate("[state,mode,lastDigit,liveFired,paused,scene]")
def val(p):
 return p.evaluate("['days','hours','minutes','seconds'].map(k=>$(k).textContent)")
def step(p,t):
 fix(p,t);p.evaluate('tickTime()')

with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
 for tz in ['Asia/Tokyo','America/New_York','Asia/Shanghai']:
  p=setup(-93784000,tz)
  assert val(p)==['01','02','03','04'],val(p)
  assert p.inner_text('#bj')=='12-30 21:56:56',p.inner_text('#bj')
  p.click('#start');assert state(p)[:2]==['count','demo']
  p.click('#home');assert state(p)[0]=='intro'
  p.click('#direct');p.click('#pause');assert state(p)[4]
  step(p,-10001);assert state(p)[0]=='free'
  for i in range(10,0,-1):
   step(p,-i*1000);assert state(p)[:3]==['count','live',i],state(p)
  step(p,-1);assert state(p)[:3]==['count','live',1]
  step(p,0);assert state(p)[:4]==['show','live',1,True]
  step(p,500);p.click('#home');assert val(p)==['00']*4
  step(p,1000);assert state(p)[0]=='intro'
  p.close();print('clock ok',tz)
 p=setup(-3000);assert state(p)[:3]==['count','live',3];step(p,40000);assert state(p)[0]=='show';p.close()
 p=setup(42000);assert state(p)[0]=='intro' and val(p)==['00']*4
 p.click('#start');p.wait_for_timeout(10100);assert state(p)[:2]==['show','demo'],state(p)
 p.click('#pause');p.click('#pause');p.click('#choose')
 p.locator('.type').nth(2).click();assert p.evaluate('type===2 && !cycle')
 for i in range(11):p.click('#skip')
 assert state(p)[0]=='free'
 p.click('#choose');p.click('#density');p.click('#cycle');assert p.evaluate('!cycle');p.click('#cycle')
 p.mouse.click(200,180);assert p.evaluate('type===1')
 p.mouse.move(420,230);p.mouse.down();p.wait_for_timeout(700)
 assert p.evaluate('down.held')
 p.mouse.move(600,190,steps=5);p.mouse.up();assert p.evaluate('type===1 && !down')
 p.click('#clear');assert p.evaluate('!particles.length && !rockets.length && !cityLightEvents.length')
 p.click('#finish');assert state(p)[0]=='end'
 with p.expect_download() as dl:p.click('#share')
 assert dl.value.path().stat().st_size>10000
 p.click('#againFree');p.click('#replay');p.click('#home');p.click('#audioBtn');p.click('#voiceOn');p.keyboard.press('Escape')
 assert not p.locator('#audioPanel').is_visible()
 p.close();print('interaction ok')
 for s in ['https://example.test/spring-festival-fireworks/','https://example.test/']:
  p=setup(86400000,site=s,server=target-3600000)
  assert p.evaluate("verified && Math.abs(TARGET-beijingNow()-3600000)<1100"),val(p)
  p.close();print('host path + device skew ok',s)
 p=setup(-90000,site='https://example.test/',server=None)
 assert p.evaluate('!verified') and val(p)[2:]==['01','30']
 p.click('#start');step(p,-7600);assert state(p)[:3]==['count','live',8]
 p.close();print('bad Date header + live takeover ok')
 p=setup(-20000)
 p.evaluate("Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'))")
 step(p,15000)
 p.evaluate("delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
 assert state(p)[0]=='show'
 print('background resume ok')
 p.close()
 p=setup(-89786000)
 for z in [(320,568),(360,640),(390,844),(768,1024),(1366,768),(1920,1080),(1024,700),(844,390),(740,360),(568,320),(480,320),(375,667),(800,600),(412,915)]:
  w,h=z;p.set_viewport_size(dict(width=w,height=h));p.wait_for_timeout(100)
  issue=p.evaluate("""()=>{
  const rect=s=>document.querySelector(s).getBoundingClientRect()
  const overlap=(a,b)=>a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom
  let err=[]
  const el=['.brand','.headbuttons','.yearline','#title','.units','#start','#direct','#note','#sync']
  for(let [i,s] of el.entries()){
   let a=rect(s);if(!a.width)continue;
   if(a.left<-.1||a.right>innerWidth+.1||a.top<0||a.bottom>innerHeight+.1)err.push(s+' clipped')
   for(let v of el.slice(i+1))if(overlap(a,rect(v)))err.push(s+' intersects '+v)
  }
  return err
  }""");assert not issue,(z,issue);print(z,"ok")
 p.close()
 b.close()
assert not errors,errors
print("All checks passed")
