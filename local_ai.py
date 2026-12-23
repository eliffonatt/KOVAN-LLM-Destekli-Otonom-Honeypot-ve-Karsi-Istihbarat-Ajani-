import json,time
from urllib.request import Request,build_opener,ProxyHandler,HTTPRedirectHandler

class LocalOnly(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def call(endpoint,payload=None):
    body=json.dumps(payload).encode() if payload is not None else None
    req=Request('http://127.0.0.1:11434/api/'+endpoint,body,{'Content-Type':'application/json'})
    with build_opener(ProxyHandler({}),LocalOnly()).open(req,timeout=150 if body else 3) as response:
        return json.load(response)

def models():
    names=[]
    for m in call('tags')['models']:
        name=m['name']
        if m.get('remote_host') or m.get('remote_model') or any(x in name.lower() for x in ('cloud','embed','rerank')):
            continue
        names.append(name)
    return sorted(names,key=lambda n:n!='qwen2.5:3b')

import re
def generate(model,prompt,schema):
    result=call('generate',dict(model=model,prompt=prompt,format=schema,stream=False,options=dict(temperature=0.55,num_ctx=4096,num_predict=220)))
    if not result.get('done'):raise ValueError()
    return json.loads(result['response'])
def note(model,history):
    schema=dict(type='object',properties={'note':dict(type='string')},required=['note'])
    prompt='Kurgusal Kovan şirketinde arşiv bakımından söz eden tek cümlelik Türkçe bir iç duyuru yaz. Komut, bağlantı, sayı veya kişi adı yazma. JSON note alanına yaz. Son sanal işlemler: '+str(history)
    text=generate(model,prompt,schema)['note'].strip()
    if not 8<=len(text)<=160 or not re.fullmatch(r'[A-Za-zÇĞİÖŞÜçğıöşü ,.!-]+',text) or not re.search('arşiv|bakım',text,re.I):raise ValueError()
    return text

def evidence(events):
    codes={e['tech'] for e in events}
    facts=[]
    for code,text in [
        ('T1033','Sanal kullanıcı adı sorgulandı.'),
        ('T1082','Sanal sistem adı sorgulandı.'),
        ('T1083','Dizin içeriği listelendi.'),
        ('T1005','Sentetik maaş kayıtları içeren yem dosya okundu.'),
        ('HMAC','Planlı testte HMAC denetimi günlük kopyasındaki değişikliği saptadı. Özgün kayıt korundu.'),
        ('FALLBACK','Planlı kesinti benzetiminde hazır yanıt kullanıldı. Ollama kapatılmadı.')]:
        if code in codes:facts.append(text)
    if any(e['action']=='cd arsiv' for e in events):
        facts.append('Hassas arşiv klasörüne girildi.')
    if any(e['action']=='pwd' for e in events):
        facts.append('Geçerli dizin sorgulandı.')
    if any(e['action'] in ('cat bilgi.txt','cat not.txt') for e in events):
        facts.append('Sanal bir bilgilendirme dosyası okundu.')
    if not facts:facts.append('Sanal terminalde işlem kaydedildi.')
    if 'T1005' not in codes:facts.append('Yem dosyasının okunduğuna dair kayıt yok.')
    if 'HMAC' in codes:focus='Bütünlük'
    elif 'T1005' in codes:focus='Gizlilik'
    elif 'FALLBACK' in codes:focus='Erişilebilirlik'
    elif codes.intersection({'T1083','T1082','T1033'}) or any(e['action']=='cd arsiv' for e in events):focus='Gizlilik'
    else:focus='Olağan kullanım'
    return dict(bulgular=facts,odak=focus)

def check(raw,facts):
    issues=[]
    if re.search(r'\b(whoami|hostname|pwd|ls|cat|cd|vm)\b|sanal makine|/home/',raw,re.I):
        issues.append('Teknik ayrıntıları olay günlüğünden kontrol edin.')
    if re.search(r'çalındı|sızdırıldı|ele geçirildi|saldırı gerçekleşti|yetkisiz erişim gerçekleşti|dışarı aktarıldı[. ]|\d+\s*puan',raw,re.I):
        issues.append('Bu kayıtlardan kesin ihlal ya da veri kaybı sonucu çıkarılamaz.')
    if facts['odak']!='Olağan kullanım' and facts['odak'].casefold().replace('̇','') not in raw.casefold().replace('̇',''):
        issues.append('Yorumda ilgili güvenlik ilkesi açıkça belirtilmemiş olabilir.')
    return issues

def profile(model,events):
    facts=evidence(events)
    system=('Yerel güvenlik laboratuvarında savunma analistisin. Yalnızca sağlanan bulguları yorumla. '
            'Sade Türkçe, tek paragraf, üç kısa cümle yaz. İlk cümlede en önemli bulgunun güvenlik açısından '
            'neden önemli olduğunu ve ilgili ilkeyi belirt. İkinci cümlede kanıtın sınırını açıkla. '
            'Son cümlede yöneticiye bulguya özgü tek bir uygulanabilir kontrol öner. '
            'Komutları anlatma, olayları sıralama, puan hesaplama. Niyet, gerçek saldırı veya veri kaybı varsayma. '
            'Olağan kullanımda gereksiz alarm üretme. Başlık veya liste kullanma.')
    start=time.monotonic()
    r=call('generate',dict(model=model,system=system,prompt=json.dumps(facts,ensure_ascii=False),stream=False,
                          options=dict(temperature=0,num_ctx=4096,num_predict=220,repeat_penalty=1.1)))
    raw=r.get('response')
    if not r.get('done') or not isinstance(raw,str) or not raw.strip():raise ValueError()
    return raw,dict(model=r.get('model') or model,seconds=round(time.monotonic()-start,2),created_at=r.get('created_at'),
                    tokens=r.get('eval_count'),done_reason=r.get('done_reason'),events=len(events),
                    warnings=check(raw,facts),facts=facts,version='4.4')
