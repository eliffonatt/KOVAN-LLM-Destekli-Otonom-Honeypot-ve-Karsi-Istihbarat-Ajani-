from flask import Flask,request,session,abort,jsonify,send_file,Response
from pathlib import Path
import os,secrets,getpass,webbrowser,threading,time,json,io,socketserver,logging
os.chdir(Path(__file__).resolve().parent)
import network
import vault,engine,local_ai,report
from waitress import serve
app=Flask(__name__)
app.secret_key=secrets.token_bytes(32)
app.config.update(SESSION_COOKIE_SAMESITE='Strict',SESSION_COOKIE_HTTPONLY=True,MAX_CONTENT_LENGTH=9*1024*1024,PERMANENT_SESSION_LIFETIME=3600)
url='http://127.0.0.1:8765'
active={}
names=[]
model=''
guard=threading.Lock()
def create(src,city):
    s=engine.Session(src,city)
    active[s.sid]=s
    return s
def close(s):
    with s.lock:s.closed=True
    active.pop(s.sid,None)
def snapshot():
    groups={}
    for x in vault.load():
        g=groups.setdefault(x['sid'],dict(events=[],analysis=''))
        if 'analysis' in x:g.update(analysis=x['analysis'],ollama=x.get('ollama'))
        else:g['events'].append(x);g.update(analysis='',ollama=None)
    return groups
@app.before_request
def gate():
    if request.host!='127.0.0.1:8765':abort(403)
    if request.method=='POST' and (request.headers.get('Origin')!=url or (not request.is_json and request.path!='/capture')):abort(403)
@app.after_request
def safe(r):
    r.headers['Cache-Control']='no-store'
    r.headers['Content-Security-Policy']="default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'"
    return r
@app.get('/')
@app.get('/terminal')
def index():return app.send_static_file('index.html')
@app.errorhandler(vault.InvalidTag)
def damaged(e):return jsonify(error='Bütünlük hatası! Günlük veya anahtar değişmiş. Rapor üretimi durdu.'),409
@app.post('/capture')
def capture():
    if not session.get('admin') or request.mimetype!='application/octet-stream':abort(403)
    g=snapshot().get(request.args.get('sid'),{})
    try:return jsonify(network.parse(request.get_data(),g.get('events',[])))
    except Exception:return jsonify(error='Tek arayüzlü IPv4 TCP 9022 kaydı seçin. En fazla 9 MB, 50 bin çerçeve ve 5 bin ilgili paket.'),400
@app.post('/api/<op>')
def api(op):
    global model,names
    p=request.get_json()
    if op=='login':
        with guard:
            if not vault.auth(p.get('password','')):
                time.sleep(.6)
                return jsonify(error='Parola hatalı'),401
        session.clear();session.permanent=True;session['admin']=True
        return jsonify(True)
    if not session.get('admin'):return jsonify(error='Giriş gerekli'),401
    sid=p.get('sid','')
    if op=='logout':session.clear();return jsonify(True)
    if op=='scan':
        try:names=local_ai.models()
        except Exception:names=[]
        model=model if model in names else next(iter(names),'')
        return jsonify(names=names,model=model)
    if op=='select':
        if p['name'] and p['name'] not in names:abort(400)
        model=p['name'];return jsonify(True)
    if op=='state':
        return jsonify(groups=snapshot(),live=list(active),model=model,cities=engine.cities,scenarios=engine.scenarios)
    if op=='new':
        city=int(p.get('city',0))
        if not 0<=city<len(engine.cities):abort(400)
        return jsonify(create('Web',city).sid)
    if op=='bench':
        if not model:return jsonify(error='Önce yerel model seçin.'),400
        return jsonify(engine.bench(model))
    if op in ['run','close']:
        s=active.get(sid)
        if not s or s.source!='Web':abort(409)
        if op=='close':close(s);return jsonify(True)
        if 'exercise' in p:
            line=engine.scenarios[p['exercise']][int(p['step'])]
            return jsonify(s.run(line,model,True))
        return jsonify(s.run(p['cmd'][:160],model))
    g=snapshot().get(sid)
    if not g:abort(404)
    rows=g['events']
    if op=='profile':
        if not model:return jsonify(error='Yerel model seçin.'),400
        selected=model
        try:out,meta=local_ai.profile(selected,rows)
        except Exception:
            return jsonify(error='Yeni Ollama yanıtı alınamadı. Servisi ve seçili modeli kontrol edin. Önceki kayıt değişmedi.'),502
        with vault.lock:
            if len(snapshot()[sid]['events'])!=len(rows):return jsonify(error='Yeni olay geldi. Analizi tekrarlayın.'),409
            vault.append(dict(sid=sid,analysis=out,ollama=meta))
        return jsonify(out)
    if op=='pdf':return send_file(io.BytesIO(report.pdf(rows,g['analysis'])),mimetype='application/pdf')
    if op=='json':return jsonify(**g,score=rows[-1]['risk'],recommendation=engine.basic(rows))
    if op=='basic':return jsonify('Kovan bulguları • '+' '.join(local_ai.evidence(rows)['bulgular']))
    abort(404)
class TCP(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(60)
        s=create('TCP',0)
        s.port=self.client_address[1]
        try:
            self.wfile.write(b'lab-01 | demo\n$ ')
            for _ in range(100):
                line=self.rfile.readline(512)
                if not line or line.strip()==b'exit':break
                self.wfile.write(s.run(line.decode(errors='replace'),model)['out'].encode()+b'\n$ ')
        except OSError:pass
        finally:close(s)
if __name__=='__main__':
    if not vault.file.exists():
        if (vault.root/'log.db').exists():raise SystemExit('Anahtar kasası eksik.')
        pw=getpass.getpass('Yeni yonetici parolasi (en az 10 karakter): ')
        if pw!=getpass.getpass('Tekrar: '):raise SystemExit('Parolalar farkli.')
        vault.create(pw)
    else:pw=getpass.getpass('Kovan yonetici parolasi: ')
    try:vault.unlock(pw);vault.load()
    except vault.InvalidTag:raise SystemExit('Parola veya gunluk dogrulanamadi.')
    del pw
    tcp=socketserver.ThreadingTCPServer(('127.0.0.1',9022),TCP)
    threading.Thread(target=tcp.serve_forever,daemon=True).start()
    print(url)
    threading.Timer(1,lambda:webbrowser.open(url)).start()
    serve(app,host='127.0.0.1',port=8765,threads=8,channel_timeout=600)
