import http.server, tempfile, threading, functools, subprocess, zipfile, time, ctypes
from selenium import webdriver
from app import Path, ROOT, FF, download, destination

with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp)
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=tmp))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    subprocess.check_call([FF,'-loglevel','error','-f','lavfi','-i','testsrc2=size=320x180:rate=15','-t','2','-c:v','libx264',base/'clip.mp4'])
    subprocess.check_call([FF,'-loglevel','error','-i',base/'clip.mp4','-c','copy','-f','hls',base/'clip.m3u8'])
    for ext in ['mp4','m3u8']:
        events=[]
        download(dict(urls=[url+'clip.'+ext],frame=url,title='Тест'),base/'out',lambda *x:events.append(x),threading.Event())
        print(events[-1][0]); assert events[-1][0]=='done',ascii(events[-1])
    marker='VideoMenuTest'+str(server.server_port)
    (base/'index.html').write_text(f'<title>{marker}</title><video controls src="clip.mp4"></video>')
    opt=webdriver.FirefoxOptions(); opt.add_argument('-headless')
    with webdriver.Firefox(options=opt) as d:
        package=ROOT/'VideoMenu-1.0.1.xpi'
        print(d.install_addon(str(package),temporary=True))
        d.uninstall_addon('video-menu@asrock.local')
        with zipfile.ZipFile(package) as src,zipfile.ZipFile(base/'test.xpi','w') as dst:
            for file in src.namelist():
                code=src.read(file)
                if file=='background.js':
                    code+=f'''\nbrowser.tabs.onUpdated.addListener((id,change,tab)=>{{if(change.status==='complete' && tab.url==='{url}') start({{frameId:0,mediaType:'video',srcUrl:'{url}clip.mp4'}},tab);}});'''.encode()
                dst.writestr(file,code)
        d.install_addon(str(base/'test.xpi'),temporary=True)
        d.get(url)
        for _ in range(100):
            files=list(destination().glob(marker+' - *.mp4'))
            if files: break
            time.sleep(.2)
        assert files,'native download failed'
        assert files[0].read_bytes()==(base/'clip.mp4').read_bytes()
        files[0].unlink()
        print('Firefox native OK')
