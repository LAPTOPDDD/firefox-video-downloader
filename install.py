import json, os, shutil, subprocess, sys, winreg, zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
os.chdir(root)
name = 'local.video_menu'
key = r'Software\Mozilla\NativeMessagingHosts' + '\\' + name
manifest = root / 'host.json'
if '--remove' in sys.argv:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
        if winreg.QueryValue(k, '') != str(manifest):
            raise SystemExit('Зарегистрирована другая копия')
    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key)
    raise SystemExit('Регистрация удалена')
xpi = root / 'VideoMenu-1.0.1.xpi'
with zipfile.ZipFile(xpi.with_suffix('.tmp'),'w',zipfile.ZIP_DEFLATED) as z:
    for file in Path('firefox').iterdir():
        if file.suffix in ('.js','.svg','.json'):
            z.write(file,file.name)
if xpi.exists() and xpi.read_bytes()==xpi.with_suffix('.tmp').read_bytes():
    xpi.with_suffix('.tmp').unlink()
else:
    xpi.with_suffix('.tmp').replace(xpi)
if '--xpi' in sys.argv:
    print(xpi)
    sys.exit(0)
if not (root/'lib/yt_dlp').exists() or '--update' in sys.argv:
    subprocess.check_call([sys.executable,'-m','pip','install','--upgrade','--target','lib','yt-dlp[default]'])
ffmpeg = shutil.which('ffmpeg')
if not ffmpeg or not shutil.which('ffprobe'):
    raise SystemExit('Установите FFmpeg: winget install Gyan.FFmpeg')
Path('ffmpeg.path').write_text(ffmpeg, encoding='utf8')
Path('python.path').write_text(sys.executable, encoding='utf8')
csc = Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
if not Path('VideoMenu.exe').exists() or Path('Host.cs').stat().st_mtime_ns > Path('VideoMenu.exe').stat().st_mtime_ns:
    subprocess.check_call([csc,'/nologo','/target:winexe','/out:VideoMenu.exe','Host.cs'])
manifest.write_text(json.dumps(dict(name=name,description='Video Menu',path=str(root/'VideoMenu.exe'),
                                   type='stdio',allowed_extensions=['video-menu@asrock.local'])),encoding='utf8')
with winreg.CreateKey(winreg.HKEY_CURRENT_USER,key) as k:
    winreg.SetValueEx(k,'',0,winreg.REG_SZ,str(manifest))
print('Готово. Firefox: about:debugging#/runtime/this-firefox > Загрузить временное дополнение >',xpi)
