"""Self-contained web/API regression. Optional playwright + Chromium. No paid services."""
import json,threading,sys,shutil,tempfile,http.server,urllib.request,urllib.error
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
import bridge
events=[]
class Mock(http.server.BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_OPTIONS(self):
  self.send_response(200);self.send_header('Access-Control-Allow-Origin','*');self.send_header('Access-Control-Allow-Methods','POST');self.send_header('Access-Control-Allow-Headers','*');self.end_headers()
 def do_POST(self):
  kind=self.path[1:];o=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
  events.append((kind,dict(self.headers),o))
  msg=json.dumps({'message':'Mock OK','changes':[{'shot':1,'title':'接口测试'}]},ensure_ascii=False)
  ans={'chat':{'choices':[{'message':{'content':msg}}]},'responses':{'output':[{'content':[{'text':msg}]}]},'anthropic':{'content':[{'text':msg}]},'ollama':{'message':{'content':msg}},'hook':json.loads(msg),'bad':{'changes':[{'shot':1,'source':'oops'}]}}
  self.send_response(int(kind) if kind.isdigit() else 200);self.send_header('Content-Type','application/json');self.send_header('Access-Control-Allow-Origin','*');self.end_headers();self.wfile.write(json.dumps(ans.get(kind,{})).encode())
with tempfile.TemporaryDirectory() as folder,sync_playwright() as pw:
 work=Path(folder);shutil.copytree(root/'sample',work/'sample',ignore=shutil.ignore_patterns('cache','preview','delivery'))
 app=bridge.make_server(work/'sample',0);mock=http.server.ThreadingHTTPServer(('127.0.0.1',0),Mock)
 for s in (app,mock):threading.Thread(target=s.serve_forever,daemon=True).start()
 url='http://'+app.address+'/';dest='http://127.0.0.1:'+str(mock.server_port)+'/'
 try:urllib.request.urlopen(url+'api/info',b'{}');raise AssertionError('missing token')
 except urllib.error.HTTPError as e:assert e.code==403
 browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
 page=browser.new_page(viewport={'width':1290,'height':920},reduced_motion='reduce')
 errs=[];page.on('pageerror',lambda e:errs.append(str(e)));page.on('dialog',lambda dlg:dlg.accept())
 page.set_default_timeout(9000);page.goto(url)
 click=page.click;ev=page.evaluate
 click('#localStart');click('#loadDir');page.wait_for_function('total()===3 && !localTask')
 click('#localStart')
 for action in ('doctor','check','preview','export'):
  click('#'+action);page.wait_for_function('!localTask',timeout=90000)
  assert ev('latest&&!latest.error'),ev('latest')
  if action in ('preview','export'):
   assert ev('latest.report.frames')==90
   req=urllib.request.Request(url[:-1]+ev('latest.url'),headers={'Range':'bytes=0-15'})
   assert len(urllib.request.urlopen(req).read())==16
 click('#close')
 click('#send');page.get_by_text('连接 Agent 或 Webhook').click();click('#probe');page.wait_for_selector('#answer .diff')
 click('#close')
 for kind in ('chat','responses','anthropic','ollama','hook','bad','401','429','503','307'):
  click('#linkBtn');page.select_option('#kind',kind if kind in ('chat','responses','anthropic','ollama') else 'hook')
  page.fill('#url',dest+kind)
  if page.locator('#model').count():page.fill('#model','mock-test')
  page.fill('#secret','test-secret')
  if kind=='chat':click('#review');page.fill('#wire','test plan');click('#goWire')
  else:click('#probe')
  page.wait_for_function('!job')
  assert events[-1][0]==kind,(kind,events[-1],ev('$("netMsg").textContent'))
  headers={k.lower():v for k,v in events[-1][1].items()};body=events[-1][2]
  if kind=='anthropic':assert headers['x-api-key']=='test-secret' and 'anthropic-version' in headers
  else:assert headers['authorization']=='Bearer test-secret'
  if kind=='chat':assert body['messages'][-1]['content']=='test plan'
  if kind=='responses':assert body['store']==False and 'input' in body
  if kind=='hook':assert body['event']=='test' and 'plan' not in body
  if kind.isdigit():assert kind in ev('$("netMsg").textContent')
  elif kind=='bad':assert not page.locator('.diff').count()
  else:assert page.locator('.diff').count()
  if kind=='chat':
   click('#answer .form button');assert ev("d.shots[0].title")=='接口测试'
   click('#more');page.get_by_text('切换上次编辑前后版本').click();assert ev("d.shots[0].title")=='先看结果'
  else:click('#close')
 assert ev("!JSON.stringify(localStorage).includes('test-secret')")
 click('#linkBtn');page.select_option('#kind','hook');page.fill('#url','http://not-allowed.invalid/post');click('#probe');assert 'HTTPS' in ev('$("netMsg").textContent')
 click('#close');click('#linkBtn');page.select_option('#kind','hook');page.fill('#url','http://127.0.0.1:1/demo');click('#probe');page.wait_for_function('!job');assert page.locator('.error').count()
 # Test the standalone page's direct CORS branch as well.
 import functools
 static=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=root))
 threading.Thread(target=static.serve_forever,daemon=True).start()
 page.goto('http://127.0.0.1:'+str(static.server_port)+'/CutFlow.html')
 assert not ev('desk')
 click('#linkBtn');page.select_option('#kind','hook');page.fill('#url',dest+'hook')
 click('#review');page.fill('#wire','standalone edit');click('#goWire');page.wait_for_function('!job')
 assert events[-1][2]['task']=='standalone edit' and page.locator('.diff').count()==1
 click('#close');click('#more');click('#taps');assert ev('clickSound')
 click('#close');click('#localStart');assert page.get_by_text('开启本机助手').count()==1
 static.shutdown()
 assert not errs,errs
 browser.close();app.shutdown();mock.shutdown()
 print('PASS: protected session, test & task, 5 adapters, 4 HTTP errors, offline, malformed response, undo, local engine + ranged playback')
