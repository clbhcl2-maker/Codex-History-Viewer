"""Windows x64 release builder. Only the build downloads locked inputs."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, tempfile, urllib.request, zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = 'Codex-Lighthouse-v1.0.0'
LOCK = json.loads((ROOT/'scripts/inputs.json').read_text())
CSC = Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
EXE = 'Codex Lighthouse.exe'
OPTIONS = {'启用悬浮按钮':'--button','关闭悬浮按钮':'--stop',
           '登录时启动悬浮按钮':'--startup','取消登录启动':'--no-startup'}

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def inputs(cache):
    cache.mkdir(parents=True,exist_ok=True)
    for name,(url,digest) in LOCK.items():
        path=cache/name
        if not path.exists():
            print('Downloading',name,flush=True)
            with urllib.request.urlopen(url,timeout=180) as src, tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
                shutil.copyfileobj(src,f)
            tmp=Path(f.name)
            if sha(tmp)!=digest:
                tmp.unlink()
                raise ValueError(name)
            tmp.replace(path)
        if sha(path)!=digest:raise ValueError('Unexpected SHA256: '+name)
        yield path

def compile_cs(dest,extra=()):
    subprocess.run([CSC,'/nologo','/platform:x64','/target:winexe','/codepage:65001','/optimize+',
                    '/win32icon:'+str(ROOT/'assets/lighthouse.ico'),'/out:'+str(dest),
                    ROOT/'src/ReviewButton.cs',*extra],check=True)

def wheel_member(file):
    if '.dist-info/' in file:return False
    if file.startswith("PyQt5/sip.") and file.endswith(".pyd"):return True
    if not file.startswith('PyQt5/'):return True
    return file in {
        'PyQt5/__init__.py','PyQt5/sip.pyd','PyQt5/Qt5/plugins/platforms/qwindows.dll',
        'PyQt5/Qt5/plugins/styles/qwindowsvistastyle.dll',
    } or any(file in ('PyQt5/Qt'+mod+'.pyd','PyQt5/Qt5/bin/Qt5'+mod+'.dll')
             for mod in ('Core','Gui','Widgets','Svg'))

def stage(dest,files):
    runtime=dest/'runtime'
    runtime.mkdir(parents=True)
    for p in files:
        if p.suffix=='.whl':
            with zipfile.ZipFile(p) as z:
                for f in z.namelist():
                    if wheel_member(f):z.extract(f,runtime)
        elif p.name.startswith('python-'):
            with zipfile.ZipFile(p) as z:
                # Require the OS-installed Microsoft runtime; do not redistribute it.
                for f in z.namelist():
                    if not f.lower().startswith('vcruntime'):z.extract(f,runtime)
            (runtime/'python313._pth').write_text('python313.zip\n.\n../src\n')
        elif p.name.startswith('node-'):
            with zipfile.ZipFile(p) as z:
                (runtime/'node.exe').write_bytes(z.read(p.stem+'/node.exe'))
    for folder in ('src','assets','third_party'):
        for p in (ROOT/folder).rglob('*'):
            if not p.is_file() or p.is_symlink():continue
            if folder=='src' and p.relative_to(ROOT/folder).as_posix() not in (
                'viewer.pyw','garden.py','equations.py','sidebar.py','context_meter.py','paths.py',
                'pictures.py','harbor.py','history.py','typeset.cjs','ReviewButton.cs'):continue
            if folder=='assets' and p.relative_to(ROOT/folder).as_posix() not in ('harbor.png','logo.png','lighthouse.ico'):continue
            if folder=='third_party' and p.suffix not in ('.txt','.js') and p.name not in ('LICENSE','package.json'):continue
            target=dest/p.relative_to(ROOT)
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,target)
    for name in ['LICENSE','THIRD_PARTY_NOTICES.md','docs/quickstart.txt']:
        shutil.copyfile(ROOT/name,dest/Path(name).name)
    compile_cs(dest/EXE)
    for name,mode in OPTIONS.items():
        (dest/(name+'.cmd')).write_text('@echo off\nstart "" "%~dp0'+EXE+'" '+mode+'\n',encoding='ascii')

def archive(dest,files):
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p,name in files:z.write(p,name)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--cache',type=Path,default=ROOT/'build/cache')
    parser.add_argument('--out',type=Path,default=ROOT/'dist')
    parser.add_argument('--stage',type=Path,help='Only prepare a new portable tree')
    parser.add_argument('--no-msi',action='store_true')
    args=parser.parse_args()
    files=list(inputs(args.cache.resolve()))
    if args.stage:
        stage(args.stage.resolve(),files)
        return
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)/'Codex Lighthouse'
        stage(root,files)
        artifacts=[out/(NAME+'-win-x64.zip'),out/(NAME+'-sources.zip')]
        archive(artifacts[0],((p,p.relative_to(temp)) for p in sorted(root.rglob('*')) if p.is_file()))
        archive(artifacts[1],[(p,p.name) for p in files if p.name.endswith(('.tar.gz','.tar.xz','.tgz'))]+
                [(ROOT/'scripts/inputs.json','inputs.json'),(ROOT/'THIRD_PARTY_NOTICES.md','THIRD_PARTY_NOTICES.md')])
        if not args.no_msi:
            from installer import build
            artifacts.append(out/(NAME+'-win-x64.msi'))
            build(root,next(p for p in files if p.suffix=='.nupkg'),artifacts[-1],OPTIONS)
        (out/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in artifacts),encoding='ascii')
if __name__=='__main__':main()


