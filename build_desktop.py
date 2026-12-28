"""Build a self-contained Windows x64 Phasmopelago Journal executable and zip."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parent
NAME='Phasmopelago Journal'
VERSION='2.0.0'
PACKAGE=ROOT/'phasmophobia_manual'

def main():
    if sys.platform!='win32' or sys.maxsize<=2**32:
        raise SystemExit('Build the Windows x64 application on 64-bit Windows with Python 3.12.')
    work=ROOT/'build'/'desktop'
    work.mkdir(parents=True,exist_ok=True)
    payload=work/'payload'/'phasmophobia_manual'
    if payload.exists():
        shutil.rmtree(payload)
    # Preserve dynamic pure-package paths in the frozen app; never import the
    # APWorld registration modules or bundle an actual .apworld.
    for sub in ('journal','logic','shop','data'):
        shutil.copytree(PACKAGE/sub,payload/sub,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.png'))
    (payload/'client').mkdir()
    for name in ('__init__.py','session.py'):
        shutil.copy2(PACKAGE/'client'/name,payload/'client'/name)
    shutil.copy2(PACKAGE/'LICENSE',payload/'LICENSE')
    dist=ROOT/'dist'
    subprocess.run([
        sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onefile','--windowed',
        '--name',NAME,'--icon',str(PACKAGE/'journal'/'static'/'art'/'phasmopelago.ico'),'--distpath',str(dist),'--workpath',str(work/'work'),
        '--specpath',str(work),'--add-data',str(payload)+os.pathsep+'phasmophobia_manual',
        '--hidden-import','yaml','--collect-all','websockets','--collect-all','webview',
        '--hidden-import','webview.platforms.winforms','--hidden-import','webview.platforms.edgechromium',
        '--hidden-import','clr','--collect-all','pythonnet','--collect-all','clr_loader',
        str(ROOT/'launch_desktop.py'),
    ],cwd=ROOT,check=True)
    output=work/'package'/NAME
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    exe=dist/(NAME+'.exe')
    if not exe.is_file():
        raise RuntimeError('PyInstaller did not produce the expected executable.')
    # Windowed exe exits with nonzero code on any frozen backend failure.
    try:
        subprocess.run([str(exe),'--self-test'],cwd=dist,check=True,timeout=150)
    finally:
        log=Path(os.environ.get('LOCALAPPDATA') or Path.home())/NAME/'desktop.log'
        if log.is_file():
            print(log.read_text(encoding='utf-8',errors='replace')[-15000:])
    # Copy only the verified single-file binary and documentation into the ZIP.
    shutil.copy2(exe,output/exe.name)
    shutil.copy2(ROOT/'LICENSE',output/'LICENSE.txt')
    (output/'START_HERE.txt').write_text(
        'Phasmopelago Journal '+VERSION+' (Windows x64 portable application)\n\n'
        'Extract the ZIP. Run Phasmopelago Journal.exe. Python and app libraries are included.\n'
        'Enter the Archipelago room port, player slot name, and optional room password.\n'
        'Full custom server addresses are supported.\n'
        'Requires Microsoft Edge WebView2 Runtime (normally present on Windows 11).\n'
        'This is a portable single-executable application; it is not code signed.\n'
        'Use the included v2.0.0 APWorld for newly generated seeds. Existing v1.9-compatible rooms can continue using the Journal. Alpha 11/12 rooms do not need to be regenerated for this client update.\n'
        'Closing the main window closes the detached windows and disconnects the room.\n'
        'If the downloaded file is blocked, check Properties on this ZIP before extracting.\n'
        'If launch fails, see %LOCALAPPDATA%\\Phasmopelago Journal\\desktop.log.\n',
        encoding='utf-8')
    archive=dist/f'Phasmopelago_Journal_v{VERSION}_Windows_x64.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for file in sorted(output.rglob('*')):
            if file.is_file():
                z.write(file,Path(NAME)/file.relative_to(output))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert NAME+'/'+NAME+'.exe' in z.namelist()
    print('Built:',archive)

if __name__=='__main__':
    main()
