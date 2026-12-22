#!/usr/bin/env python3
"""CutFlow desktop helper. Standard library only. No service registration."""
import argparse, json, secrets, sys, os, subprocess, tempfile, threading, webbrowser, shutil
import urllib.request, urllib.error, urllib.parse, http.server, ipaddress, re, socket
from pathlib import Path
HOME=Path(__file__).resolve().parent
ENGINE=HOME/'skills/cutflow/scripts/cut.py'
MAX=2_000_000
TOKEN=secrets.token_urlsafe(32)
BUSY=threading.Lock()
REMOTE=threading.BoundedSemaphore(3)
MEDIA={}
def require(ok,detail):
    if not ok:raise ValueError(detail)
def encode(x):return json.dumps(x,ensure_ascii=False,allow_nan=False).encode()
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
def relay(o):
    target=o.get('url','')
    u=urllib.parse.urlsplit(target)
    require(u.hostname and u.scheme in ('https','http') and not u.username and not u.password and not u.fragment and not re.search(r'[\s\\]',target),'请填写完整接口地址')
    local=u.hostname in ('127.0.0.1','localhost','::1')
    require(local or u.scheme=='https','远程连接需要 HTTPS')
    if not local:
        require(all(ipaddress.ip_address(r[4][0]).is_global for r in socket.getaddrinfo(u.hostname,u.port or 443,type=socket.SOCK_STREAM)),'私网地址不可用，请改用本机服务或公网 HTTPS')
    headers={'Content-Type':'application/json','Accept':'application/json, text/plain'}
    key=o.get('key','')
    require(isinstance(key,str) and '\r' not in key and '\n' not in key and len(key)<8192,'密钥格式无效')
    if o.get('kind')=='anthropic':
        headers['anthropic-version']='2023-06-01'
        if key:headers['x-api-key']=key
    elif key:headers['Authorization']='Bearer '+key
    require(isinstance(o.get('body'),dict),'需要 JSON 对象')
    req=urllib.request.Request(target,data=encode(o['body']),headers=headers,method='POST')
    try:
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
        with opener.open(req,timeout=65) as r:
            data=r.read(MAX+1)
            require(len(data)<=MAX,'响应超过 2 MB，请缩短任务')
            return {'status':r.status,'text':data.decode('utf-8-sig',errors='replace')}
    except urllib.error.HTTPError as e:
        return {'status':e.code,'text':''}
    except (TimeoutError,socket.timeout):raise ValueError('服务超时，请先确认对方是否已收到任务')
    except urllib.error.URLError:raise ValueError('连接失败，请核对服务地址、端口、网络及 HTTPS 证书')
def local(o,project):
    action=o['action']
    auto=action in ('speech','join','highlights')
    require(auto or action in ['check','preview','export','doctor','load'],'未知操作')
    if action=='load':
        p=project/'plan.json'
        require(p.is_file() and not p.is_symlink() and p.stat().st_size<=MAX,'工程目录中需要 plan.json')
        return {'plan':json.loads(p.read_text(encoding='utf-8-sig'))}
    require(BUSY.acquire(False),'有本地任务正在运行，请稍后再试')
    temp=None
    try:
        argv=[sys.executable,'-X','utf8',str(ENGINE),action]
        if auto:
            argv=[sys.executable,'-X','utf8',str(ENGINE.with_name('autoedit.py')),str(project),'--mode',action];action='export'
        elif action!='doctor':
            plan=o['plan']
            require(isinstance(plan,dict) and plan.get('schema')=='cutflow/1','无效计划')
            with tempfile.NamedTemporaryFile(dir=project,delete=False,suffix='.json',prefix='.cutflow-') as f:
                temp=Path(f.name);f.write(encode(plan))
            argv.append(str(temp))
        r=subprocess.run(argv,stdin=subprocess.DEVNULL,capture_output=True,text=True,encoding='utf-8',errors='replace',cwd=HOME)
        require(r.returncode==0,(r.stderr.strip() or '运行失败，请检查素材')[-1300:])
        log=r.stdout.strip()
        out={'log':log[-2400:]}
        if action in ['preview','export']:
            match=re.search(r'([a-f0-9]{16})[/\\]film\.mp4$',log)
            require(match,'请在项目中查看导出记录')
            folder=project/('delivery' if action=='export' else 'preview')/match[1]
            movie=folder/'film.mp4'
            require(movie.is_file() and project in movie.resolve().parents,'未找到本地成片')
            ident=secrets.token_urlsafe(20)
            MEDIA[ident]=movie
            while len(MEDIA)>16:MEDIA.pop(next(iter(MEDIA)))
            if auto:out['plan']=json.loads((folder/'plan.json').read_text(encoding='utf8'))
            out.update(url='/media/'+ident,report=json.loads((folder/'report.json').read_text(encoding='utf-8')),path=str(movie))
        return out
    finally:
        if temp:temp.unlink(missing_ok=True)
        BUSY.release()
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def valid(self):return self.headers.get('Host')==self.server.address
    def reply(self,status,obj,mime='application/json; charset=utf-8'):
        body=obj if isinstance(obj,bytes) else encode(obj)
        self.send_response(status);self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store');self.send_header('X-Frame-Options','DENY')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    def do_GET(self):
        if not self.valid():return self.reply(403,{})
        if self.path in ('/','/CutFlow.html'):
            html=(HOME/'CutFlow.html').read_text(encoding='utf-8')
            return self.reply(200,html.replace('<!--DESKTOP-->','<meta name="cutflow-session" content="'+TOKEN+'">',1).encode(),'text/html; charset=utf-8')
        if self.path.startswith('/media/') and self.path[7:] in MEDIA:
            try:
                p=MEDIA[self.path[7:]]
                if self.server.project not in p.resolve().parents:return self.reply(403,{})
                with p.open('rb') as f:
                    size=os.fstat(f.fileno()).st_size;start,end=0,size-1
                    m=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
                    if m:
                        start=int(m[1]);end=min(end,int(m[2] or end))
                        if start>end:return self.reply(416,{})
                    self.send_response(206 if m else 200)
                    self.send_header('Accept-Ranges','bytes');self.send_header('Content-Type','video/mp4')
                    if m:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
                    self.send_header('Content-Length',str(end-start+1));self.end_headers();f.seek(start)
                    while start<=end:
                        b=f.read(min(end-start+1,262144))
                        if not b:break
                        self.wfile.write(b);start+=len(b)
            except (BrokenPipeError,ConnectionResetError):pass
            except OSError:return self.reply(404,{})
            return
        return self.reply(404,{})
    def do_POST(self):
        if not self.valid() or self.headers.get('Origin')!='http://'+self.server.address or self.headers.get('X-CutFlow')!=TOKEN:
            return self.reply(403,{'error':'会话失效，请刷新页面'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            require(0<n<=MAX and self.headers.get_content_type()=='application/json','请求为空、非 JSON 或超过 2 MB')
            o=json.loads(self.rfile.read(n));require(isinstance(o,dict),'需要对象')
            if self.path=='/api/info':out={'project':str(self.server.project)}
            elif self.path=='/api/engine':out=local(o,self.server.project)
            elif self.path=='/api/relay':
                require(REMOTE.acquire(False),'请求较多，请稍后再试')
                try:out=relay(o)
                finally:REMOTE.release()
            elif self.path=='/api/echo':
                out={'status':200,'text':json.dumps({'message':'本机回环成功。未调用模型。','changes':[{'shot':1,'note':'先给观众看完整结果，再进入细节。'}]},ensure_ascii=False)}
            else:return self.reply(404,{})
            self.reply(200,out)
        except (BrokenPipeError,ConnectionResetError):pass
        except (ValueError,OSError) as e:self.reply(400,{'error':str(e)[:1400]})
        except Exception:self.reply(400,{'error':'请求格式有误，请检查输入后重试'})
def make_server(project,port):
    server=http.server.ThreadingHTTPServer(('127.0.0.1',port),Handler)
    server.address='127.0.0.1:'+str(server.server_port);server.project=project.resolve()
    return server
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--project',type=Path);parser.add_argument('--port',type=int,default=18763);parser.add_argument('--no-browser',action='store_true')
    args=parser.parse_args()
    project=args.project or HOME/'Inbox'
    if not args.project:project.mkdir(exist_ok=True)
    if not args.project and not args.no_browser:
        try:
            import tkinter as tk
            from tkinter.filedialog import askdirectory
            root=tk.Tk();root.withdraw()
            picked=askdirectory(title='选择素材项目文件夹，取消则读取 Inbox',initialdir=str(HOME))
            root.destroy()
            if picked:project=Path(picked)
        except Exception:print('Using Inbox. To change folder, launch with --project "path".')
    if not project.is_dir() or not (HOME/'CutFlow.html').exists():sys.exit('Extract the full ZIP first. Check project folder and CutFlow.html.')
    try:s=make_server(project,args.port)
    except OSError:s=make_server(project,0)
    link='http://'+s.address+'/'
    print('CutFlow',link,'|',s.project,'| Ctrl+C to stop',flush=True)
    if not args.no_browser:webbrowser.open(link)
    try:s.serve_forever()
    except KeyboardInterrupt:pass
    finally:s.server_close()
