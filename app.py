import json, os, queue, re, subprocess, sys, tempfile, threading, uuid, winreg
from pathlib import Path
from urllib.parse import urlsplit
import tkinter as tk
from tkinter import ttk

ROOT = Path(__file__).resolve().parent
FF = Path((ROOT/'ffmpeg.path').read_text(encoding='utf8'))
HIDDEN = subprocess.CREATE_NO_WINDOW

def destination():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders') as k:
            path = os.path.expandvars(winreg.QueryValueEx(k,'{374DE290-123F-4565-9164-39C4925E467B}')[0])
    except OSError:
        path = Path.home()/'Downloads'
    return Path(path)/'Видео'

def valid(url):
    if not isinstance(url,str) or len(url)>16384 or re.search(r'[\x00-\x20]',url):
        return False
    parsed = urlsplit(url)
    return parsed.scheme in ('http','https') and parsed.hostname and parsed.username is None

def download(data, folder, emit, stop):
    folder.mkdir(parents=True,exist_ok=True)
    env = dict(os.environ, PYTHONPATH=str(ROOT/'lib'), PYTHONIOENCODING='utf-8', PYTHONUTF8='1')
    urls = [u for u in data['urls'][:14] if valid(u)]
    frame = data.get('frame')
    last = 'Нет доступных источников'
    with tempfile.TemporaryDirectory(dir=folder,prefix='.video-') as tmp:
        for index,url in enumerate(urls,1):
            if stop.is_set(): return
            emit('status',f'Источник {index} из {len(urls)}  ·  {urlsplit(url).hostname}')
            cmd = [sys.executable,'-u','-m','yt_dlp','--ignore-config','--no-plugin-dirs','--no-playlist',
                   '--playlist-items','1','--no-simulate','--no-warnings','--no-colors','--newline','--progress',
                   '--progress-template','download:PROG %(progress._percent_str)s %(progress._speed_str)s',
                   '--print','after_move:FILE %(filepath)s','--ffmpeg-location',str(FF.parent),
                   '--socket-timeout','15','--retries','2','--fragment-retries','2','--abort-on-unavailable-fragments',
                   '--concurrent-fragments','4','--windows-filenames','--js-runtimes','node',
                   '-f','bv*+ba/b','-S','res,ext:mp4:m4a','-P',tmp,'-o',f'{index}.%(ext)s']
            if valid(frame) and frame != url:
                origin = urlsplit(frame)
                cmd += ['--referer',f'{origin.scheme}://{origin.netloc}/']
            result = None
            with subprocess.Popen(cmd+['--',url],cwd=ROOT/'lib',env=env,stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace',creationflags=HIDDEN) as p:
                emit('process',p)
                for line in p.stdout:
                    if line.startswith('PROG '): emit('progress',line[5:].strip())
                    elif line.startswith('FILE '): result = Path(line[5:].strip())
                    elif 'ERROR:' in line: last = re.sub(r'https?://\S+', '[ссылка]',line.strip())[:250]
            emit('process',None)
            if stop.is_set(): return
            if p.returncode or not result or not result.is_file() or result.parent.resolve()!=Path(tmp).resolve(): continue
            probe = subprocess.run([FF.with_name('ffprobe.exe'),'-v','error','-select_streams','V:0','-show_entries',
                                    'stream=width','-of','csv=p=0',str(result)],capture_output=True,creationflags=HIDDEN)
            if probe.returncode or not probe.stdout.strip():
                last = 'В файле нет видеодорожки'
                continue
            title = re.sub(r'[<>:"/\\|?*\x00-\x1f]', ' ',data.get('title','')).strip(' .')[:90] or 'Видео'
            suffix = result.suffix.lower()
            if suffix not in ('.mp4','.m4v','.webm','.mkv','.mov','.avi','.flv','.ts','.mpeg','.mpg','.ogv','.3gp'):
                suffix = '.video'
            target = folder/f'{title} - {uuid.uuid4().hex[:6]}{suffix}'
            result.rename(target)
            emit('done',target)
            return
    emit('error',last)

def main():
    data = json.loads(sys.stdin.buffer.read())
    folder = destination()
    window = tk.Tk()
    window.title('Скачать видео')
    window.configure(bg='white',padx=22,pady=18)
    window.resizable(False,False)
    def label(size,color):
        w=tk.Label(window,bg='white',fg=color,font=('Segoe UI',size),wraplength=470,justify='left',anchor='w')
        w.pack(fill='x',pady=4)
        return w
    heading=label(15,'#132745')
    heading.config(text='Скачивание видео')
    label(10,'#405572').config(text=data.get('title','')[:100])
    bar=ttk.Progressbar(window,length=470,mode='indeterminate')
    bar.pack(pady=12)
    bar.start()
    status=label(10,'#125ad9')
    detail=label(10,'#405572')
    detail.config(text=str(folder))
    events=queue.Queue()
    stop=threading.Event()
    process=None
    finished=False
    def close():
        if finished: window.destroy()
        else:
            stop.set()
            window.withdraw()
    window.protocol('WM_DELETE_WINDOW',close)
    button=ttk.Button(window,text='Отмена',command=close)
    button.pack(side='right',pady=(12,0))
    def worker():
        try: download(data,folder,lambda *args:events.put(args),stop)
        except Exception as e: events.put(('error',str(e)))
        finally: events.put(('end',None))
    def poll():
        nonlocal process,finished
        while not events.empty():
            kind,value=events.get()
            if kind=='process': process=value
            elif kind=='status': status.config(text=value)
            elif kind=='progress':
                match=re.search(r'([\d.]+)%',value)
                if match:
                    bar.stop(); bar.config(mode='determinate',value=float(match[1]))
                status.config(text=value)
            elif kind in ('error','done'):
                bar.stop(); bar.config(mode='determinate',value=100 if kind=='done' else 0)
                button.config(text='Закрыть')
                if kind=='done':
                    heading.config(text='Видео сохранено')
                    status.config(text=value.name)
                    ttk.Button(window,text='Показать в папке',command=lambda f=value:subprocess.Popen(['explorer.exe','/select,',str(f)])).pack(side='left',pady=(12,0))
                else:
                    heading.config(text='Не удалось скачать видео')
                    status.config(text=value,fg='#ac3045')
                    detail.config(text='Запустите воспроизведение и повторите попытку. Защищённые потоки не поддерживаются.')
            elif kind=='end': finished=True
        if stop.is_set():
            if process and process.poll() is None:
                subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],creationflags=HIDDEN,capture_output=True)
            if finished: window.destroy(); return
        if not finished: window.after(120,poll)
    threading.Thread(target=worker).start()
    poll()
    window.mainloop()

if __name__=='__main__': main()
