"""Per-user installer. Preserve unknown files and user edits. Supports v1 upgrades."""
from pathlib import Path
import shutil,sys,os,argparse,filecmp,json,hashlib,datetime,tempfile
def files(root):
    return {f.relative_to(root).as_posix():f for f in root.rglob('*') if (f.is_file() or f.is_symlink()) and '__pycache__' not in f.parts and f.suffix!='.pyc'}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--target',type=Path,help='custom skills directory, replaces defaults')
    parser.add_argument('--dry-run',action='store_true')
    opt=parser.parse_args();home=Path.home()
    targets=[home/'.agents/skills']
    for folder in [home/'.claude',home/'.trae',home/'.qwen',home/'.kiro',home/'.openclaw',home/'.config/agents',home/'.cursor',home/'.gemini',home/'.copilot',home/'.config/opencode',home/'.windsurf',home/'.codeium/windsurf']:
        if folder.is_dir():targets.append(folder/'skills')
    if os.getenv('CODEX_HOME') and Path(os.environ['CODEX_HOME']).expanduser().resolve()!=home/'.codex':
        targets.append(Path(os.environ['CODEX_HOME']).expanduser()/'skills')
    if opt.target:targets=[opt.target.expanduser()]
    src=Path(__file__).resolve().parent/'skills'
    packs=sorted(p for p in src.glob('cutflow*') if (p/'SKILL.md').is_file())
    if len(packs)!=4:sys.exit('Missing files. Extract the full ZIP first.')
    old=json.loads((src.parent/'previous.json').read_text(encoding='utf8'))
    previous=[old,json.loads((src.parent/'v2.json').read_text())]
    failed=False
    for dest in targets:
        try:
            todo=[]
            for p in packs:
                dst=dest/p.name
                if dst.is_symlink():raise FileExistsError('Preserved link: '+str(dst))
                if dst.exists():
                    current=files(dst)
                    if any(f.is_symlink() for f in dst.rglob('*')):raise FileExistsError('Preserved linked files in '+str(dst))
                    if all(k in current and filecmp.cmp(f,current[k],shallow=False) for k,f in files(p).items()):continue
                    if not current or not any({p.name+'/'+k:sha(f) for k,f in current.items()}=={k:v for k,v in prior.items() if k.startswith(p.name+'/')} for prior in previous):
                        raise FileExistsError('Conflict, preserved: '+str(dst))
                todo.append((p,dst))
            if todo and not opt.dry_run:
                dest.mkdir(parents=True,exist_ok=True)
                backup=dest.parent/'cutflow-backups'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
                with tempfile.TemporaryDirectory(dir=dest.parent) as work:
                    for p,dst in todo:shutil.copytree(p,Path(work)/p.name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
                    changes=[]
                    try:
                        for p,dst in todo:
                            prev=None
                            if dst.exists():
                                backup.mkdir(parents=True,exist_ok=True);prev=backup/dst.name;dst.rename(prev)
                            changes.append((dst,prev));(Path(work)/p.name).rename(dst)
                    except OSError:
                        for dst,prev in reversed(changes):
                            if dst.exists():dst.rename(Path(work)/dst.name)
                            if prev:prev.rename(dst)
                        raise
                    if backup.exists():print('Backup:',backup)
            print('PLAN' if opt.dry_run else 'OK',dest,' | new/updated:',len(todo),' | unchanged:',4-len(todo))
        except OSError as exc:print('SKIPPED',exc);failed=True
    print('Restart your agent. If discovery is unavailable, ask it to read cutflow/SKILL.md from the folder above.')
    if failed:sys.exit(1)
if __name__=='__main__':main()
