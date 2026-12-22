"""Import a local media folder, edit audio and video together, export a reversible cut."""
import argparse,re,subprocess,sys,json,tempfile,os,math,wave,shutil
from pathlib import Path
from cut import check,probe,stream,duration,subtitle_file,timing,ff,render,dump,doctor
def ranges(path,end,mode,audio):
    if mode=='join':return [(0,end)]
    if mode=='highlights':
        n=min(end,6)
        start=round(max(0,(end-n)*.4),1)
        return [(start,n)]
    if not audio:return [(0,end)]
    cmd=['ffmpeg','-nostdin','-nostats','-threads','2','-protocol_whitelist','file','-i',str(path),'-vn','-af','silencedetect=n=-38dB:d=0.85','-f','null','-']
    proc=subprocess.run(cmd,stderr=subprocess.PIPE,encoding='utf8',errors='replace')
    check(proc.returncode==0,'音频分析失败 '+path.name)
    groups=[];prev=0
    for a,b in re.findall(r'silence_start: ([\d.e+-]+).*?silence_end: ([\d.e+-]+)',proc.stderr,re.S):
        stop=min(end,round(float(a)+.25,1))
        if stop-prev>=.4:groups.append((prev,round(stop-prev,1)))
        prev=max(prev,round(float(b)-.25,1))
    if end-prev>=.4:groups.append((prev,round(end-prev,1)))
    if sum(d for a,d in groups)<min(1,end) or len(groups)>100:return [(0,end)]
    return groups
def main(root,mode,aspect):
    doctor()
    folder=root/'assets' if (root/'assets').is_dir() else root
    check(not folder.is_symlink(),'素材目录不可为链接')
    paths=sorted([p for p in folder.iterdir() if p.is_file() and not p.is_symlink() and p.suffix.lower() in '.mp4 .mov .webm .m4v .mkv .avi .jpg .jpeg .webp .png'.split()],key=lambda p:[int(x) if x.isdigit() else x.lower() for x in re.split(r'(\d+)',p.name)])
    check(0<len(paths)<=120,'请选择含 1–120 个视频或图片的目录，可直接放在根目录或 assets 内')
    shots=[];cues=[];pos=0;segments=[]
    for p in paths:
        v=stream(p,'video');img=p.suffix.lower() in ['.png','.jpg','.jpeg','.webp']
        if not shots and aspect=='auto':
            w,h=v['width'],v['height']
            if any(int(x.get('rotation',0))%180 for x in v.get('side_data_list',[])):w,h=h,w
            aspect='1:1' if .85<w/h<1.18 else '9:16' if h>w else '16:9'
        end=3 if img else math.floor(duration(p,'video')*10+.00001)/10
        check(end>=.1,'无有效时长 '+p.name)
        audio=not img and any(x['codec_type']=='audio' for x in probe(p)['streams'])
        sub=p.with_suffix('.srt')
        titles=subtitle_file(sub) if sub.is_file() and not sub.is_symlink() else []
        for a,d in ranges(p,end,mode,audio):
            check(len(shots)<120 and pos+d<=600.00001,'超过 120 镜或 600 秒，请切换精华模式或分批')
            shots.append({'source':p.relative_to(root).as_posix(),'in':a,'duration':d,'note':p.stem,'fx':'cut','title':'','text':''})
            segments.append((p,a,d,audio))
            for x,y,line in titles:
                if min(a+d,y)-max(a,x)>.06:cues.append((pos+max(0,x-a),pos+min(d,y-a),line))
            pos=round(pos+d,1)
    check(shutil.disk_usage(root).free>(256+pos*12)*1048576,'空间不足，请分批')
    with tempfile.TemporaryDirectory(dir=root) as td:
        tmp=Path(td);wav=tmp/'sync.wav'
        with wave.open(str(wav),'wb') as out:
            out.setparams((2,2,48000,0,'NONE','NONE'))
            for p,a,d,has in segments:
                count=round(d*48000)
                if not has:out.writeframes(bytes(count*4));continue
                ff('-ss',a,'-protocol_whitelist','file','-i',p,'-map','0:a:0','-vn','-af',f'aresample=48000,apad,atrim=end_sample={count},afade=t=in:d=0.008,afade=t=out:st={d-.008}:d=0.008','-ac',2,'-c:a','pcm_s16le','part.wav',cwd=tmp)
                with wave.open(str(tmp/'part.wav'),'rb') as inp:out.writeframes(inp.readframes(count))
                (tmp/'part.wav').unlink()
        from cut import fingerprint
        def keep(p):
            dst=root/('CF-'+fingerprint(p)[:20]+p.suffix)
            if dst.exists():check(not dst.is_symlink() and fingerprint(dst)==fingerprint(p),'已存在冲突文件')
            else:p.rename(dst)
            return dst.name
        voice=keep(wav) if any(e[-1] for e in segments) else ''
        srt=''
        if cues:
            sub=tmp/'sync.srt';sub.write_text(''.join(f'{i}\n{timing(a)} --> {timing(b)}\n{line}\n\n' for i,(a,b,line) in enumerate(cues,1)),encoding='utf8');srt=keep(sub)
        plan=dict(schema='cutflow/1',project=root.name,profile='tutorial' if mode=='speech' else 'showcase',aspect=aspect,voice=voice,srt=srt,shots=shots,music='music.mp3' if (root/'music.mp3').is_file() else '',sounds=[])
        path=tmp/'plan.json';dump(path,plan);saved=root/keep(path)
    render(saved,'check')
    print('PLAN',saved.name)
    render(saved,'preview')
    render(saved,'export')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('folder',type=Path);a.add_argument('--mode',choices=['join','speech','highlights'],default='speech');a.add_argument('--aspect',choices=['auto','16:9','1:1','9:16'],default='auto')
    o=a.parse_args()
    try:main(o.folder.resolve(),o.mode,o.aspect)
    except Exception as e:sys.exit('CutFlow · '+str(e))
