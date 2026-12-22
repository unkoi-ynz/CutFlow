#!/usr/bin/env python3
"""CutFlow • offline, non-destructive short-form edit engine. Python 3.9+."""
import argparse, json, math, re, shutil, subprocess, sys, tempfile, wave, struct, hashlib, os, time
from pathlib import Path
from fractions import Fraction
from functools import lru_cache

def check(ok,msg):
    if not ok: raise ValueError(msg)
def run(*args,cwd=None):
    r=subprocess.run([str(x) for x in args],cwd=cwd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,encoding='utf8',errors='replace')
    check(r.returncode==0,r.stderr[-1600:] or str(args[0])+' failed')
    return r.stdout
def ff(*a,cwd=None):
    return run('ffmpeg','-nostdin','-v','error','-xerror','-threads',2,'-filter_threads',2,'-filter_complex_threads',2,*a,cwd=cwd)
def doctor():
    check(sys.version_info>=(3,9),'Python 3.9+')
    for p in ('ffmpeg','ffprobe'):
        check(shutil.which(p),p+' 未加入 PATH')
        print(run(p,'-version').splitlines()[0])
    check('libx264' in run('ffmpeg','-encoders') and ' ass ' in run('ffmpeg','-filters'),'需要带 libx264 和 libass 的 FFmpeg')
    if shutil.which('fc-list') and not run('fc-list',':lang=zh').strip():print('警告：未发现中文字体，请安装 Noto Sans CJK SC 后预览')
def dump(p,v):
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
@lru_cache(None)
def probe(p):
    return json.loads(run('ffprobe','-v','error','-protocol_whitelist','file','-show_streams','-show_format','-of','json',p))
def stream(p,k):
    s=next((s for s in probe(p)['streams'] if s['codec_type']==k and not (k=='video' and s.get('disposition',{}).get('attached_pic'))),None)
    check(s,f'{p} 缺少 {k} 轨');return s
def duration(p,k):
    s=stream(p,k)
    return float(s.get('duration') or probe(p)['format'].get('duration',0))
def number(x):
    check(type(x) in [float,int] and math.isfinite(x) and x>=0,'时间或坐标必须为非负有限数字');return x
def file(root,name):
    check(isinstance(name,str) and name and not Path(name).is_absolute(),'需要工程相对路径')
    p=(root/name).resolve()
    check(root in p.parents and p.is_file() and p.suffix.lower() in '.wav .mp3 .m4a .flac .aac .ogg .opus .mp4 .webm .m4v .mkv .mov .avi .png .jpg .jpeg .webp .srt'.split(),'找不到或不支持素材 '+name)
    return p
def timing(t,ass=False):
    m=100 if ass else 1000
    s,f=divmod(round(t*m),m);h,s=divmod(s,3600)
    return (str(h) if ass else f'{h:02}')+f':{s//60:02}:{s%60:02}'+(f'.{f:02}' if ass else f',{f:03}')
def subtitle_file(p):
    def sec(t):
        h,m,s,f=map(int,re.split('[:,.]',t));check(m<60 and s<60,'无效 SRT 时间');return h*3600+m*60+s+f/1000
    cues=[]
    for block in re.split(r'\n\s*\n',p.read_text(encoding='utf-8-sig').strip()):
        lines=block.splitlines()
        if lines and lines[0].isdigit():lines.pop(0)
        check(len(lines)>1 and re.fullmatch(r'\d+:\d\d:\d\d[,.]\d{3}\s*-->\s*\d+:\d\d:\d\d[,.]\d{3}',lines[0].strip()),'请使用 UTF-8 纯文本 SRT')
        a,b=map(sec,lines[0].split('-->'));cues.append((a,b,'\n'.join(lines[1:])))
    return cues
def prepare(root,d):
    check(d.get('schema')=='cutflow/1' and d.get('aspect') in ('16:9','9:16','1:1'),'工程版本或画幅错误')
    check(isinstance(d.get('shots'),list) and 1<=len(d['shots'])<=120,'需要 1–120 个镜头')
    frames=0;clips=[];cues=[];warn=[];names=set()
    paths=[shot.get('source') for shot in d['shots']]+[d.get(a) for a in ('voice','music','srt') if d.get(a)]+[e.get('source') for e in d.get('sounds',[])]
    missing=[]
    for name in paths:
        try:file(root,name)
        except ValueError:missing.append(str(name))
    check(not missing,'下列素材缺失或路径不支持：'+', '.join(dict.fromkeys(missing)))
    if d.get('srt') and any(s.get('text') for s in d['shots']):warn.append('外部 SRT 将替代所有逐镜字幕')

    def media(n):
        names.add(n);return file(root,n)
    for i,s in enumerate(d['shots'],1):
        p=media(s.get('source')); stream(p,'video')
        img=p.suffix.lower() in ('.png','.jpg','.jpeg','.webp')
        start=number(s.get('in',0));length=number(s['duration'])
        n=round(length*30)
        check(n>=3 and abs(length*30-n)<.001,'每镜至少 3 帧，时长请对齐 30fps（如 1.5 秒）')
        check((img and start==0) or (not img and start+length<=duration(p,'video')+.035),f'镜头 {i} 素材时长不足或图片入点非零')
        check(s.get('fx','cut') in ('cut','fade','zoom'),'fx 仅支持 cut/fade/zoom')
        check(all(0<=number(s.get(k,.5))<=1 for k in ('x','y')),'焦点范围 0–1')
        check(40<=number(s.get('size',96))<=180,'标题字号 40–180')
        check(len(s.get('title',''))*s.get('size',96)<=(950 if d['aspect']=='9:16' else 1640 if d['aspect']=='16:9' else 950),'标题可能超出画面，请缩短或缩小')
        a=frames/30;frames+=n
        if s.get('text','').strip():cues.append((a,frames/30,s['text'].strip()))
        clips.append((p,img,start,n,s))
    total=frames/30
    check(total<=600,'短片上限 600 秒，请分段制作')
    v=media(d['voice']) if d.get('voice') else None
    bg=media(d['music']) if d.get('music') else None
    if v:check(abs(duration(v,'audio')-total)<=.1,'旁白和时间线相差超过 0.1 秒，请按录音调整镜头')
    else:warn.append('没有旁白，源视频原声默认静音')
    if bg:stream(bg,'audio')
    check(len(d.get('sounds',[]))<=32,'单次最多 32 个音效')
    for e in d.get('sounds',[]):
        stream(media(e['source']),'audio')
        check(number(e['at'])<total and number(e.get('gain',.25))<=1,'音效位置或增益错误')
    if d.get('srt'):cues=subtitle_file(media(d['srt']))
    last=0
    for a,b,t in cues:
        check(last<=a and a<b<=total+.001 and t.strip(),'字幕重叠、空白或越界');last=b
        if len(t.splitlines())>2 or max(map(len,t.splitlines()))>(20 if d['aspect']!='16:9' else 32):warn.append(f'{a:.2f}s 字幕较长，请复核小屏换行')
        if len(t)/(b-a)>7:warn.append(f'{a:.2f}s 字幕偏快，请复核')
    if not cues:warn.append('未设置字幕')
    return clips,frames,cues,v,bg,warn,names
def fingerprint(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
    return h.hexdigest()
def labels(out,w,h,s,cues,at,dur,font):
    def plain(t):return t.replace('\\','＼').replace('{','｛').replace('}','｝').replace('\n',r'\N')
    scale=min(w,h)/1080
    sub=round(50*scale);title=round(s.get('size',96)*scale)
    header=f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{font},{sub},&H00FFFFFF,&H00FFFFFF,&H30140908,&H60140908,-1,0,0,0,100,100,0,0,1,{3*scale},1,2,{w//16},{w//16},{h//10},1
Style: Heading,{font},{title},&H00EBFFB3,&H00FFFFFF,&H40140908,&H80140908,-1,0,0,0,100,100,0,0,1,{2*scale},1,8,20,20,{h//9},1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    if s.get('title'):header+='Dialogue: 1,0:00:00.00,'+timing(dur,True)+r',Heading,,0,0,0,,{\fad(90,60)}'+plain(s['title'])+'\n'
    for a,b,t in cues:
        if b>at and a<at+dur:header+=f'Dialogue: 0,{timing(max(a-at,0),True)},{timing(min(b-at,dur),True)},Sub,,0,0,0,,'+plain(t)+'\n'
    out.write_text(header,encoding='utf8')
def dimensions(aspect,preview):
    w,h={'16:9':(1920,1080),'9:16':(1080,1920),'1:1':(1080,1080)}[aspect]
    return (w//2,h//2) if preview else (w,h)
def qa(path,expected=None):
    p=Path(path).resolve();v=stream(p,'video');a=stream(p,'audio')
    facts=dict(width=v['width'],height=v['height'],frames=int(v['nb_frames']),fps=float(Fraction(v['avg_frame_rate'])),codec=v['codec_name'],audio=a['codec_name'],seconds=duration(p,'video'),av_delta=round(abs(duration(p,'video')-duration(p,'audio')),4))
    check(facts['codec']=='h264' and facts['fps']==30 and facts['audio']=='aac' and facts['av_delta']<.11 and v['pix_fmt']=='yuv420p','编码、帧率或音画时长不符合交付规范')
    if expected:check((v['width'],v['height'],facts['frames'])==expected,'分辨率或帧数异常')
    ff('-i',p,'-map','0:v:0','-map','0:a:0','-f','null','-')
    print(json.dumps(facts));return facts
def render(plan,mode):
    doctor()
    plan=Path(plan).resolve();root=plan.parent
    d=json.loads(plan.read_text(encoding='utf-8-sig'))
    clips,frames,cues,voice,music,warnings,names=prepare(root,d)
    full=mode=='export';w,h=dimensions(d['aspect'],not full)
    font=d.get('font') or ('Microsoft YaHei' if os.name=='nt' else 'PingFang SC' if sys.platform=='darwin' else 'Noto Sans CJK SC')
    check(not re.search('[,\r\n]',font),'字体名无效')
    need=round(128+frames/30*(10 if full else 4))
    print(f'{frames} 帧 · {frames/30:.3f} 秒 · 暂按 {need} MiB 预留磁盘，串行编码')
    for t in warnings:print('请检查',t)
    check(shutil.disk_usage(root).free>need*1048576,'空间不足，先换到空闲磁盘或拆分工程')
    if mode=='check':return
    cache=root/'cache';dest=root/('delivery' if full else 'preview')
    for folder in (cache,dest):
        check(not folder.is_symlink(),'输出目录不能是链接');folder.mkdir(exist_ok=True)
    hashes={k:fingerprint(file(root,k)) for k in sorted(names)}
    version=fingerprint(Path(__file__))+run('ffmpeg','-version').splitlines()[0]
    key=hashlib.sha256(json.dumps([version,d,hashes,mode,font],sort_keys=True).encode()).hexdigest()[:16]
    final=dest/key
    if final.exists():check((final/'report.json').is_file(),'目标版本不完整，请先移到备份位置')
    if (final/'report.json').exists():
        check(not final.is_symlink() and all((final/f).is_file() and not (final/f).is_symlink() for f in ['plan.json','film.mp4','captions.srt','report.json']),'输出不完整，请先将该版本目录移到备份位置')
        check(fingerprint(final/'film.mp4')==json.loads((final/'report.json').read_text())['sha256'],'已交付文件被修改，请移走该版本目录再试')
        qa(final/'film.mp4',(w,h,frames));print('复用',final/'film.mp4');return
    with tempfile.TemporaryDirectory(dir=cache) as work:
        tmp=Path(work);parts=[];pos=0;reused=0;stamp=time.monotonic()
        for i,(p,img,begin,n,s) in enumerate(clips):
            labels(tmp/'clip.ass',w,h,s,cues,pos/30,n/30,font)
            fx=s.get('fx','cut');x=s.get('x',.5);y=s.get('y',.5)
            vf=f'fps=30,scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x101421,setsar=1'
            if fx=='zoom':
                vf+=f",zoompan=z='1+0.25*min(1,on/{max(1,int(n*.55))})':x='(iw-iw/zoom)*{x}':y='(ih-ih/zoom)*{y}':d=1:s={w}x{h}:fps=30"
            elif fx=='fade':vf+=f',fade=in:0:{min(9,n//3)}'
            vf+=',ass=clip.ass,format=yuv420p'
            ck=hashlib.sha256(str((version,hashes[s['source']],begin,n,vf,fingerprint(tmp/'clip.ass'))).encode()).hexdigest()[:24]
            part=cache/(ck+'.mp4')
            mark=part.with_suffix('.sha256')
            check(not part.is_symlink() and not mark.is_symlink(),'缓存不能是符号链接')
            if part.exists():
                try:
                    check(mark.is_file() and mark.read_bytes()==fingerprint(part).encode('ascii'),'坏缓存')
                    check(int(stream(part,'video')['nb_frames'])==n,'坏缓存');reused+=1
                except (ValueError,KeyError):part.rename(cache/(ck+'.broken-'+str(time.time_ns())))
            if not part.exists():
                inp=['-loop','1','-framerate','30'] if img else ['-ss',str(begin)]
                ff(*inp,'-protocol_whitelist','file','-i',p,'-map','0:V:0','-an','-vf',vf,'-frames:v',n,'-c:v','libx264','-threads',2,'-preset','veryfast','-crf',17 if full else 23,'-video_track_timescale',30000,'segment.mp4',cwd=tmp)
                check(int(stream(tmp/'segment.mp4','video')['nb_frames'])==n,f'镜头 {i+1} 解码帧数不足，请提前入点或缩短时长')
                probe.cache_clear();os.replace(tmp/'segment.mp4',part)
                (tmp/'stamp').write_bytes(fingerprint(part).encode('ascii'));os.replace(tmp/'stamp',mark)
            parts.append("file '../"+part.name+"'");pos+=n
        (tmp/'list.txt').write_text('\n'.join(parts),encoding='ascii')
        out=tmp/'output';out.mkdir()
        inputs=[];filters=[];tracks=[]
        def track(args,gain,delay=0):
            idx=len(tracks)+1;inputs.extend(args)
            filters.append(f'[{idx}:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,volume={gain},adelay={round(delay*1000)}:all=1,apad,atrim=duration={frames/30}[a{idx}]')
            tracks.append(f'[a{idx}]')
        if voice:track(['-protocol_whitelist','file','-i',voice],1)
        else:track(['-f','lavfi','-i','anullsrc=r=48000:cl=stereo'],1)
        if music:track(['-stream_loop','-1','-protocol_whitelist','file','-i',music],.10)
        for e in d.get('sounds',[]):track(['-protocol_whitelist','file','-i',file(root,e['source'])],e.get('gain',.25),e['at'])
        filters.append(''.join(tracks)+f'amix=inputs={len(tracks)}:normalize=0,alimiter=limit=0.92:level=false:latency=true[m]')
        movie=out/'film.mp4'
        ff('-f','concat','-safe','0','-i','list.txt',*inputs,'-filter_complex',';'.join(filters),'-map','0:v','-map','[m]','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',movie,cwd=tmp)
        report=qa(movie,(w,h,frames))
        report.update(warnings=warnings,sources=hashes,sha256=fingerprint(movie),cached_shots=reused,elapsed=round(time.monotonic()-stamp,2),font=font,mode=mode)
        dump(out/'report.json',report);dump(out/'plan.json',d)
        (out/'captions.srt').write_text(''.join(f'{j}\n{timing(a)} --> {timing(b)}\n{t}\n\n' for j,(a,b,t) in enumerate(cues,1)),encoding='utf8')
        out.rename(final);print('复用镜头',reused,'/',len(clips),final/'film.mp4')
def init(root,demo):
    root=Path(root).resolve()
    check(not (root/'plan.json').exists(),'已有 plan.json，拒绝覆盖')
    if demo:check(not root.exists() or not any(root.iterdir()),'测试需要空目录')
    for name in ('assets','audio','cache','preview','delivery','versions','temp'):
        (root/name).mkdir(exist_ok=True,parents=True)
    shots=[]
    if demo:
        doctor()
        for i,(title,caption,color) in enumerate([('先看结果','三秒链路测试','0x102e37'),('跟随操作','推近并提示','0x272244'),('检查成片','核对音画与结尾','0x123c3a')],1):
            name=f'assets/{i}.mp4'
            ff('-f','lavfi','-i',f'color=c={color}:s=1280x720:r=30:d=1.2','-vf',"drawgrid=w=64:h=64:t=1:c=white@0.08,drawbox=x=480:y=308:w=320:h=104:c=white@0.25:t=2,drawbox=x=496:y=324:w="+str(92*i)+":h=72:c=0xa8fada:t=fill",'-threads',2,'-c:v','libx264',root/name)
            shots.append(dict(duration=1,source=name,text=caption,title=title,fx=['cut','zoom','fade'][i-1]))
        with wave.open(str(root/'audio/pulse.wav'),'wb') as wav:
            wav.setparams((1,2,48000,0,'NONE','NONE'))
            wav.writeframes(b''.join(struct.pack('<h',int(5500*math.sin(t*math.tau*freq/48000)*math.exp(-t/5000)*min(1,t/300))) for freq in (440,554.37,659.25) for t in range(48000)))
    else:
        shots=[dict(duration=n,source=f'assets/{i}.mp4',title=t,text='',fx='cut') for i,(t,n) in enumerate(zip(['先看结果','演示界面','编辑素材','导出交付'],[6,11,8.5,4.5]),1)]
    plan=dict(schema='cutflow/1',project='链路测试' if demo else root.name,profile='tutorial',aspect='16:9',voice='audio/pulse.wav' if demo else 'audio/voice.wav',music='',sounds=[],shots=shots)
    dump(root/'plan.json',plan)
    if demo:render(root/'plan.json','preview')
    else:print(root/'plan.json')
def main():
    a=argparse.ArgumentParser(description=__doc__);sub=a.add_subparsers(dest='mode',required=True)
    sub.add_parser('doctor')
    for m in ['init','demo','check','preview','export','qa']:
        sub.add_parser(m).add_argument('path')
    c=sub.add_parser('compare');c.add_argument('before');c.add_argument('after');c.add_argument('second',type=float);c.add_argument('output')
    args=a.parse_args();m=args.mode
    if m=='doctor':doctor()
    elif m in ('init','demo'):init(args.path,m=='demo')
    elif m=='qa':qa(args.path)
    elif m=='compare':
        t=number(args.second);out=Path(args.output).resolve()
        check(not out.exists() and out.suffix.lower()=='.png','需要新的 PNG 路径')
        opts=[]
        for f in [args.before,args.after]:
            p=Path(f).resolve();check(t<duration(p,'video'),'比较时刻越界')
            opts.extend(['-ss',t,'-i',p])
        ff(*opts,'-filter_complex','[0:v]scale=-2:540[l];[1:v]scale=-2:540[r];[l][r]hstack','-frames:v',1,out)
        check(out.exists(),'没有解码出对比帧')
    else:render(args.path,m)
if __name__=='__main__':
    try:main()
    except (ValueError,TypeError,AttributeError,KeyError,OSError,IndexError,ZeroDivisionError) as exc:sys.exit('CutFlow 已停止 · '+str(exc))
