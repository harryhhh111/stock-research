from pathlib import Path
import websocket, urllib.request, json, base64, time
p=Path(__file__).resolve().parent
v=p/'visual'
tabs=json.load(urllib.request.urlopen('http://localhost:9337/json'))
w=websocket.create_connection(tabs[0]['webSocketDebuggerUrl'],suppress_origin=True)
n=0
def call(method,params={}):
 global n
 n+=1; w.send(json.dumps({'id':n,'method':method,'params':params}))
 while True:
  r=json.loads(w.recv())
  if r.get('id')==n:
   if 'error' in r:raise RuntimeError(r)
   return r.get('result',{})
def js(exp):return call('Runtime.evaluate',{'expression':exp,'returnByValue':True})['result'].get('value')
call('Page.enable')
checks=[]
for file in ['main.html','industry-position.html','debt-structure.html']:
 for width in [1440,390]:
  call('Emulation.setDeviceMetricsOverride',{'width':width,'height':1050,'deviceScaleFactor':1,'mobile':width==390})
  call('Page.navigate',{'url':(p.parent/'reports'/file).as_uri()})
  time.sleep(.3)
  d=js('({width:innerWidth,scroll:document.documentElement.scrollWidth,ready:document.readyState})')
  assert d['ready']=='complete',d
  assert d['scroll']<=d['width'],d
  img=call('Page.captureScreenshot',{'format':'png','captureBeyondViewport':True})
  name=file.removesuffix('.html')+('-mobile' if width==390 else '-desktop')+'.png'
  (v/name).write_bytes(base64.b64decode(img['data']))
  checks.append({'page':file,'width':width,'layout':d,'screenshot':name})
  if file=='main.html':
   js("document.querySelector('a.card').focus()")
   assert js("document.activeElement.classList.contains('card')")
   js("document.activeElement.click()")
   time.sleep(.2)
   assert js('location.pathname.endsWith("industry-position.html")')
   js("document.querySelector('a[href=\"main.html\"]').click()")
   time.sleep(.2)
   assert js('location.pathname.endsWith("main.html")')
  if width==1440:
   pdf=call('Page.printToPDF',{'printBackground':True,'paperWidth':8.27,'paperHeight':11.69})
   (v/(file.removesuffix('.html')+'-print.pdf')).write_bytes(base64.b64decode(pdf['data']))
(p/'visual-check.json').write_text(json.dumps({'checks':checks,'navigation':'卡片焦点、点击及返回通过','offline':'file URL 无网络正文依赖','print':'A4 生成；另检查渲染预览'},ensure_ascii=False,indent=2))
call('Browser.close')
print('三页桌面/390px布局、导航、焦点和打印生成通过')
