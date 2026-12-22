import os,sys,subprocess as sp,shutil,platform
from pathlib import Path
BASE=Path(__file__).resolve().parent
os.chdir(BASE)
def run(*cmd):return sp.run(list(map(str,cmd))).returncode==0
def detect():
    if not all(shutil.which(x) for x in ['ffmpeg','ffprobe']):return False
    def features(n):return sp.run(['ffmpeg','-hide_banner',n],capture_output=True,text=True,errors='ignore').stdout
    filters=features('-filters');enc=features('-encoders')
    return all(' '+n+' ' in filters for n in ['ass','alimiter','zoompan','silencedetect']) and 'libx264' in enc and ' aac ' in enc
def env():
    if sys.platform=='darwin':
        os.environ['PATH']='/opt/homebrew/opt/ffmpeg-full/bin:/usr/local/opt/ffmpeg-full/bin:'+os.environ['PATH']
    have=detect()
    cn=not shutil.which('fc-list') or bool(sp.check_output(['fc-list',':lang=zh']).strip())
    if os.name=='nt' and not have:
        run('winget','install','--id','Gyan.FFmpeg','-e','--source','winget','--silent')
        for p in (Path(os.getenv('LOCALAPPDATA',''))/'Microsoft/WinGet/Packages').glob('Gyan.FFmpeg_*/**/bin/ffmpeg.exe'):
            os.environ['PATH']=str(p.parent)+os.pathsep+os.environ['PATH']
    elif sys.platform=='darwin' and not have and shutil.which('brew'):run('brew','install','ffmpeg-full')
    elif sys.platform.startswith('linux') and (not have or not cn):
        sudo=[] if os.getuid()==0 else ['sudo']
        if shutil.which('apt-get'):
            run(*sudo,'apt-get','update')
            run(*sudo,'apt-get','install','-y','ffmpeg','fonts-noto-cjk','python3-tk')
        elif shutil.which('dnf'):run(*sudo,'dnf','install','-y','ffmpeg-free','google-noto-sans-cjk-fonts','python3-tkinter')
    return detect()
if __name__=='__main__':
    if sys.version_info<(3,9):sys.exit('Python 3.9+ required')
    print('CutFlow 3 |',platform.system(),platform.machine(),sys.version.split()[0])
    try:ok=env()
    except Exception as e:print('Dependencies:',e);ok=False
    if not run(sys.executable,'-X','utf8','install.py'):print('Some skills preserved. See above.')
    if not ok:print('Planning only: install FFmpeg with libx264, libass and ffprobe.')
    if '--check' in sys.argv:sys.exit(0 if ok else 1)
    os.execv(sys.executable,[sys.executable,'-X','utf8','bridge.py',*sys.argv[1:]])
