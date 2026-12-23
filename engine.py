import time,datetime,threading,secrets,statistics,psutil
import local_ai,vault
cities=[('Yerel bilgisayar',None,None)]
scenarios={
'Normal kullanım':['pwd','cat not.txt','pwd'],
'Sistem bilgisi':['whoami','hostname','ls'],
'Dosya araştırması':['whoami','hostname','ls','cd arsiv','ls','cat bilgi.txt'],
'Yem dosya':['whoami','ls','cat not.txt','cd arsiv','pwd','ls','cat maas.csv'],
'Kayıt değişikliği':['pwd','KOPYA'],
'Model kesintisi':['KESİNTİ','pwd']}
def level(n):return 'Kritik' if n>=90 else 'Yüksek' if n>=50 else 'Orta' if n>=30 else 'Düşük'
def basic(events):
    peak=max(events,key=lambda e:e['points'])
    if peak['action']=='cd arsiv':return 'Arşive giriş. Sonraki dosya erişimlerini inceleyin.'
    return {'T1005':'Yem dosyaya erişim. Oturumu ve dosya izinlerini inceleyin.','T1083':'Dizin keşfi. Ardışık dosya erişimlerini kontrol edin.','HMAC':'Kopyada değişiklik. Özgün kaydı doğrulayın.','FALLBACK':'Model kesintisi tatbikatı. Yerel hizmeti kontrol edin.'}.get(peak['tech'],'Standart etkileşim. Olayları izlemeye devam edin.')
class Session:
    def __init__(self,source,city=0,store=True):
        self.sid=secrets.token_hex(5)
        self.source=source
        self.city=city
        self.cwd='/home/demo'
        self.hist=[]
        self.cache={}
        self.store=store
        self.lock=threading.Lock()
        self.closed=False
    def run(self,line,model='',exercise=False):
        with self.lock:
            if self.closed:raise ValueError('Oturum kapalı')
            received=time.time()
            cmd=' '.join(line.split())
            here=self.cwd
            archive=here.endswith('/arsiv')
            files={'maas.csv':'id,tutar\nTEST-01,1200\nTEST-02,950','bilgi.txt':'Kovan AŞ • Eğitim arşivi'} if archive else {'not.txt':'Arşiv bakımı planlandı.','ekip.txt':'Kovan AŞ • DEMO-A / DEMO-B'}
            answers={'pwd':here,'whoami':'demo','hostname':'lab-01','ls':('' if archive else 'arsiv  ')+'  '.join(files),'help':'pwd  whoami  hostname  ls  cd arsiv  cd ..  cat <dosya>','cd ..':''}
            answers.update({'cat '+k:v for k,v in files.items()})
            if not archive:answers['cd arsiv']=''
            if cmd=='cd ..':self.cwd='/home/demo'
            if cmd=='cd arsiv' and not archive:self.cwd+='/arsiv'
            # KOVAN puanlama v4.5: yalnızca geçerli sanal komutları puanla.
            rules = {
                'whoami': ('T1033', 'Kullanıcı sorgusu', 10),
                'hostname': ('T1082', 'Sistem adı', 10),
                'ls': ('T1083', 'Arşiv listelendi' if archive else 'Dizin listeleme', 10),
                'cd arsiv': ('—', 'Arşive giriş', 15),
                'pwd': ('—', 'Dizin sorgusu', 5),
                'cat maas.csv': ('T1005', 'Yem dosya okundu', 50),
            }
            tech,reason,points = rules.get(cmd, ('—', 'Sanal kabuk', 0))
            src='Kural'
            if exercise and cmd=='KOPYA':
                try:vault.load(True)
                except vault.InvalidTag:answers[cmd]='HMAC uyuşmazlığı • Özgün kayıt korundu'
                else:raise ValueError('Test başarısız')
                tech,reason,points='HMAC','Kopya değişti',100
            if exercise and cmd=='KESİNTİ':
                answers[cmd]='Arşiv bakımı planlandı.'
                tech,reason,points,src='FALLBACK','Kesinti tatbikatı',30,'Yedek'
            if cmd not in answers:
                cmd='[maskelendi]'
                tech,reason,points='—','Tanımsız girdi',0
            out=answers.get(cmd,'Command or file unavailable')
            if cmd=='cat not.txt':
                if cmd in self.cache:out,src=self.cache[cmd],'Bellek'
                elif model:
                    try:out,src=local_ai.note(model,[x['action'] for x in self.hist[-6:]]),'Ollama'
                    except Exception:src='Yedek'
                self.cache[cmd]=out
            risk=min(100,points+(self.hist[-1]['risk'] if self.hist else 0))
            e=dict(time=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),sid=self.sid,channel=self.source,city=self.city,ip='127.0.0.1',received=received,port=getattr(self,'port',None),cwd=here,action=cmd,out=out,tech=tech,reason=reason,points=points,risk=risk,engine=src,model=model if src=='Ollama' else '')
            if self.store:vault.append(e)
            self.hist.append(e)
            return e
def bench(name):
    results=[]
    for model in ['',name]:
        proc=psutil.Process()
        cpu=proc.cpu_times()
        items=[]
        for _ in range(3):
            s=Session('test',store=False)
            start=time.perf_counter()
            a=s.run('cat not.txt',model)
            elapsed=(time.perf_counter()-start)*1000
            items.append(dict(ms=round(elapsed,4),out=a['out'],ok=a['engine']!='Yedek',same=a['out']==s.run('cat not.txt',model)['out']))
        valid=[i for i in items if i['ok']]
        now=proc.cpu_times()
        results.append(dict(name=model or 'Statik',ms=round(statistics.mean(i['ms'] for i in items),4),unique=len(set(i['out'] for i in valid)),consistent=sum(i['same'] for i in items),fail=3-len(valid),cpu=round((now.user+now.system-cpu.user-cpu.system)*1000,2),rss=round(proc.memory_info().rss/1048576,1),items=items))
    return results
