import sys,json,subprocess,tempfile,os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as work:
    w=Path(work);p=w/'中文 工程';plan=p/'plan.json'
    def call(*a,error=False,script=root/'skills/cutflow/scripts/cut.py'):
        r=subprocess.run([sys.executable,script,*a],capture_output=True,text=True)
        assert (r.returncode!=0)==error,r.stderr+r.stdout
        print(r.stdout.strip().splitlines()[-1:] or r.stderr.strip())
    def setplan(d):plan.write_text(json.dumps(d),encoding='utf8')
    def latest(kind):return max((p/kind).glob('*/film.mp4'),key=lambda f:f.stat().st_mtime_ns)
    call('demo',p);old=latest('preview')
    d=json.loads(plan.read_text(encoding='utf8'));d['shots'][0]['size']=144;setplan(d)
    call('preview',plan);new=latest('preview')
    assert old!=new and json.loads((new.parent/'report.json').read_text(encoding='utf8'))['cached_shots']==2
    call('compare',old,new,'0.5',w/'ab.png')
    for meta in (p/'cache').glob('*.sha256'):meta.write_text('bad metadata')
    d['shots'][0]['note']='cache integrity';setplan(d);call('preview',plan)
    assert json.loads((latest('preview').parent/'report.json').read_text(encoding='utf8'))['cached_shots']==0
    call('export',plan);call('qa',latest('delivery'));call('export',plan)
    d['aspect']='9:16';d['music']=d['voice'];d['sounds']=[dict(source=d['voice'],at=.5)]
    s=p/'audio/test.srt';d['srt']='audio/test.srt'
    s.write_text('1\n00:00:00,250 --> 00:00:01,800\n跨切点字幕\n',encoding='utf8')
    setplan(d);call('preview',plan)
    s.write_text('1\n00:00:00,250 --> 00:00:03,800\n越界字幕\n',encoding='utf8');call('check',plan,error=True)
    del d['srt'];d['shots'][0]['duration']=1.2;setplan(d);call('check',plan,error=True)
    d['shots'][0]['source']='../外部.mp4';setplan(d);call('check',plan,error=True)
    dst=w/'skills';install=root/'install.py'
    for i in range(2):call('--target',dst,script=install)
    assert len(list(dst.glob('*/SKILL.md')))==4
    x=dst/'cutflow/SKILL.md';x.write_text('User changes');call('--target',dst,error=True,script=install)
    assert x.read_text()=='User changes'
    print('PASS')
