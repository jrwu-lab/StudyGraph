"""Start the loopback app, optionally open browser, graceful local stop."""
from pathlib import Path
import os,time,threading,sys,urllib.request,webbrowser,json
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
os.environ['TEMP']=os.environ['TMP']=str(ROOT/'tmp')
(ROOT/'tmp').mkdir(exist_ok=True)
PORT=int(os.environ.get('STUDY_PORT','8797'))
URL='http://127.0.0.1:'+str(PORT)
STOP=ROOT/'tmp'/('stop-'+str(PORT))
http=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def ready():
    try:
        with http.open(URL+'/health',timeout=1) as response:
            return json.load(response).get('service')=='StudyGraph'
    except Exception:return False
if __name__=='__main__':
    if '--stop' in sys.argv:
        if ready():STOP.touch()
        sys.exit()
    from core import MODELS
    if not all((MODELS/f).is_file() for f in ('model.safetensors','tokenizer.json')):
        sys.exit("Missing MiniLM files. Run python setup_models.py first.")
    show='--headless' not in sys.argv
    if ready():
        if show:webbrowser.open(URL)
        sys.exit()
    STOP.unlink(missing_ok=True)
    print('StudyGraph  |  '+URL,flush=True)
    print('Press Ctrl+C to stop the local service.',flush=True)
    import uvicorn
    from app import app
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=PORT,access_log=False))
    def control():
        while not server.started:time.sleep(.2)
        if show:webbrowser.open(URL)
        while not STOP.exists():time.sleep(.5)
        STOP.unlink(missing_ok=True)
        server.should_exit=True
    threading.Thread(target=control,daemon=True).start()
    server.run()
