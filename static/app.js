const $=x=>document.querySelector(x), put=(s,t)=>$(s).textContent=t, terminal=location.pathname==='/terminal'
let state,sid='',auto=true,busy=false,started=false,last='',exp,loading=false
const msg=t=>put('#notice',t),level=n=>n>=90?'Kritik':n>=50?'Yüksek':n>=30?'Orta':'Düşük'
async function api(op,data={}){
 const r=await fetch('/api/'+op,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sid,...data})})
 if(r.status===401){$('#login').hidden=false;$('#workspace').hidden=$('nav').hidden=true;started=false}
 if(!r.ok)throw Error((await r.json().catch(()=>({}))).error||'İşlem tamamlanamadı. Oturumu kontrol edin.')
 return op==='pdf'?r.blob():r.json()
}
window.onunhandledrejection=e=>msg(e.reason.message)
function opts(id,arr,val){$(id).replaceChildren(...arr.map(([v,t])=>new Option(t,v,false,v===val)))}
async function scan(){
 let r=await api('scan')
 opts('#models',[['','Yerel kurallar'],...r.names.map(x=>[x,x])],r.model)
 if(!r.names.length)msg('Yerel model bulunamadı. Ollama açıkken tekrar tarayın.')
 else msg('')
}
async function init(){
 try{state=await api('state')}catch(e){if($('#login').hidden)msg(e.message);return}
 $('#login').hidden=true;$('#workspace').hidden=$('nav').hidden=false
 $('#terminal').hidden=!terminal;$('#soc').hidden=terminal
 if(terminal)put('#title','Sanal terminal')
 opts('#city',state.cities.map(([x],i)=>[i,x+' • simülasyon']),0)
 opts('#scenario',Object.keys(state.scenarios).map(x=>[x,x]),'Yem dosya')
 if(!state.model&&!terminal)await scan()
 else if(state.model)opts('#models',[[state.model,state.model],['','Yerel kurallar']],state.model)
 else opts('#models',[['','Yerel kurallar']],'')
 if(terminal)await fresh()
 started=true;await update()
}
$('#login').onsubmit=async e=>{e.preventDefault();await api('login',{password:$('#pw').value});$('#pw').value='';msg('');await init()}
$('#logout').onclick=async()=>{await api('logout');location.reload()}
$('#scan').onclick=scan
$('#models').onchange=()=>api('select',{name:$('#models').value})
async function fresh(){
 if(terminal&&sid&&state.live.includes(sid))await api('close')
 sid=await api('new',{city:$('#city').value});auto=false
 if(terminal)put('#screen','Kovan Linux   /   lab-01   /   '+sid+'\n')
}
function renderRows(){
 const query=$('#q').value.toLocaleLowerCase('tr'),filter=$('#filter').value
 let events=state.groups[sid]?.events||[]
 $('#events').replaceChildren(...events.slice().reverse().filter(e=>(!filter||level(e.risk)===filter)&&[e.action,e.reason,e.tech,e.engine].join(' ').toLocaleLowerCase('tr').includes(query)).map(e=>{
 const tr=document.createElement('tr')
 for(let x of [e.time.slice(11,19),e.action,e.reason,e.tech,e.engine,'+'+e.points,e.risk])tr.insertCell().textContent=x
 return tr}))
}
function bar(node,t,w){
 let a=document.createElement('div');a.textContent=t
 let b=document.createElement('div');b.className='track'
 let c=document.createElement('div');c.style.width=w+'%';b.append(c);node.append(a,b)
}
async function update(){
 if(loading)return
 loading=true
 try{
 state=await api('state')
 if(terminal)return
 let groups=state.groups,ids=Object.keys(groups).reverse(),all=Object.values(groups).flatMap(g=>g.events)
 if(auto&&!busy)sid=ids.sort((a,b)=>groups[b].events.at(-1).time.localeCompare(groups[a].events.at(-1).time))[0]||''
 if(!$('#pick').matches(':focus'))opts('#pick',ids.map(k=>[k,(state.live.includes(k)?'● ':'○ ')+groups[k].events[0].channel+' · '+k]),sid)
 const rows=groups[sid]?.events||[],e=rows.at(-1),n=e?.risk||0
 for(let id of ['pdf','json','profile','finish'])$('#'+id).disabled=!e||busy
 $('#finish').disabled=!state.live.includes(sid)||e?.channel!=='Web'||busy
 put('#follow',auto?'● Canlı takip':'Canlı izle')
 put('#score',n+' / 100   ·   '+level(n))
 let color=n>=90?'#ff8a88':n>=30?'#ffcb7d':'#60e6c5'
 $('#score').style.color=color
 let points='0,97 '+rows.map((r,i)=>340*(i+1)/rows.length+','+(97-r.risk*.93)).join(' ')
 $('#curve').innerHTML='<path d="M0 4H340M0 50H340M0 97H340" stroke="#33465b"/><polygon points="'+points+' 340,97" fill="'+color+'" opacity=".09"/><polyline points="'+points+'" stroke="'+color+'" stroke-width="3" fill="none"/>'
 put('#info',e?rows.length+' olay • '+e.reason+' (+'+e.points+')':'Senaryo seçin veya terminali açın.')
 put('#alarm',n>=90?'⚠ Kritik eşik aşıldı • '+sid+' • '+rows.find(r=>r.risk>=90).reason:'')
 if(!capture || capture.sid!==sid){
 $('#map').replaceChildren()
 put('#location',e?'Yerel bilgisayar • '+e.ip+' • Şehir belirlenemez':'Bağlantı bekleniyor')
 if(capture){capture=null;$('#frames').replaceChildren();$('#netGraph').replaceChildren();$('#netSave').hidden=true;put('#netInfo','Oturum değişti. Kaydı tekrar inceleyin.')}
 }
 let freq={}
 all.forEach(x=>freq[x.reason]=(freq[x.reason]||0)+1)
 $('#bars').replaceChildren()
 for(let [t,c] of Object.entries(freq).sort((a,b)=>b[1]-a[1]).slice(0,4))bar($('#bars'),t+' · '+c,100*c/all.length)
 put('#count',state.live.length+' açık • '+ids.length+' kayıtlı oturum • '+all.length+' olay')
 renderRows()
 const analysis=groups[sid]?.analysis||''
 const meta=groups[sid]?.ollama
 $('#basic').hidden=false
 put('#ai',meta?analysis:analysis?'Önceki sürümün yorumu arşivde. Yeni yanıt için Ollama ile yorumla düğmesine basın.':e?'Bu oturum için henüz model yanıtı yok.':'')
 if(meta){
 if(meta.warnings?.length){
 const warn=document.createElement('div')
 warn.style.color='#ffca81'
 warn.textContent='Kovan kontrolü • '+meta.warnings.join(' ')
 $('#ai').prepend(warn)
 }
 const tag=document.createElement('small')
 tag.textContent=(meta.version==='4.4'?'Ollama güvenlik yorumu • ':'Önceki sürüm • Yeniden yorumlayın • ' )+meta.model+' • '+meta.seconds+' sn • '+meta.events+' olay • '+(meta.created_at?new Date(meta.created_at).toLocaleString('tr-TR'):'Kayıtlı yanıt')+(meta.done_reason==='length'?' • Yanıt sınırına ulaşıldı':'')
 $('#ai').append(tag)
 }
 if(last!==sid+rows.length){last=sid+rows.length;put('#basic',e?await api('basic'):'Henüz kayıt yok.')}
 }finally{loading=false}
}
async function work(fn){
 if(busy)return
 busy=true;msg('')
 let controls=[...document.querySelectorAll('button,select')];controls.forEach(x=>x.disabled=true)
 try{await fn();msg('')}catch(e){msg(e.message)}
 finally{busy=false;controls.forEach(x=>x.disabled=false);await update()}
}
async function run(data){
 let e=await api('run',data)
 if(terminal){let t=$('#screen');t.textContent+='demo@lab-01:'+e.cwd+' $ '+e.action+'\n'+e.out+'\n';t.scrollTop=t.scrollHeight}
 await update()
}
$('#fresh').onclick=()=>work(fresh)
$('#shell').onsubmit=e=>{e.preventDefault();let cmd=$('#cmd').value;if(!busy&&cmd.trim()){$('#cmd').value='';work(()=>run({cmd}))}}
for(let cmd of ['whoami','ls','cat not.txt','cd arsiv','pwd','cat maas.csv','cd ..','help']){
 let b=document.createElement('button');b.textContent=cmd;b.onclick=()=>work(()=>run({cmd}));$('#chips').append(b)}
async function profile(){auto=false;msg('Ollama davranışları yorumluyor…');await api('profile')}
$('#profile').onclick=()=>work(profile)
$('#play').onclick=()=>work(async()=>{
 let exercise=$('#scenario').value
 await fresh()
 for(let step=0;step<state.scenarios[exercise].length;step++){
 msg('Senaryo • '+(step+1)+' / '+state.scenarios[exercise].length+' — '+state.scenarios[exercise][step])
 await run({exercise,step});await new Promise(r=>setTimeout(r,450))}
 if(state.model&&exercise!=='Model kesintisi')await profile()
})
$('#pick').onchange=e=>{sid=e.target.value;auto=false;e.target.blur();update()}
$('#follow').onclick=()=>{auto=true;update()}
$('#finish').onclick=()=>work(()=>api('close'))
$('#q').oninput=$('#filter').onchange=renderRows
function download(name,obj){
 let a=document.createElement('a');a.href=URL.createObjectURL(obj instanceof Blob?obj:new Blob([JSON.stringify(obj,null,2)]));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
for(let fmt of ['json','pdf'])$('#'+fmt).onclick=()=>work(async()=>download('Kovan-'+sid+'.'+fmt,await api(fmt)))
$('#export').onclick=()=>download('Deney.json',exp)
$('#bench').onclick=()=>work(async()=>{
 msg('Üç çift deneme çalışıyor. İlk model yüklemesi zaman alabilir…')
 exp=await api('bench');$('#export').hidden=false;let panel=$('#results');panel.replaceChildren()
 for(let x of exp)bar(panel,x.name+'  •  '+x.ms+' ms ortalama  •  '+x.unique+' farklı geçerli yanıt  •  '+x.consistent+'/3 tutarlı  •  '+x.fail+'/3 hata  •  '+x.cpu+' ms CPU  •  '+x.rss+' MB RAM',100*x.ms/Math.max(.001,...exp.map(y=>y.ms)))
 panel.append('Çubuklar ortalama süreyi gösterir. CPU ve RAM yalnızca Kovan sürecine aittir. Hata, yedek yanıta geçiştir. Tutarlılık tekrar okumasını ölçer.')
})
init();setInterval(()=>{if(started)update()},1400)
let capture=null
$('#inspect').onclick=()=>work(async()=>{
 const f=$('#pcap').files[0]
 if(!f||f.size>9*1024*1024)throw Error('En fazla 9 MB PCAP veya PCAPNG seçin.')
 auto=false
 const r=await fetch('/capture?sid='+encodeURIComponent(sid),{method:'POST',headers:{'Content-Type':'application/octet-stream'},body:f})
 if(!r.ok)throw Error((await r.json().catch(()=>({}))).error||'Kayıt açılamadı. Boyutu ve oturumu kontrol edin.')
 let result=await r.json()
 capture={...result,sid}
 const rows=result.rows
 put('#netInfo',result.count+' paket • '+result.seconds+' sn • '+result.matched+' olay eşleşti • '+(sid||'Oturum seçilmedi')+' • İlk 200 paket aşağıda')
 $('#netSave').hidden=false
 $('#frames').replaceChildren(...rows.slice(0,200).map(x=>{
 let tr=document.createElement('tr')
 for(let v of [x.frame,x.time,x.peer+':'+x.port,x.direction,x.flags,x.size+' / '+x.payload,x.action||'—'])tr.insertCell().textContent=v
 return tr}))
 const bins=Array(20).fill(0),start=Math.min(...rows.map(x=>x.epoch))
 for(let x of rows)bins[Math.min(19,Math.floor(20*(x.epoch-start)/(result.seconds||1)))]++
 $('#netGraph').replaceChildren()
 for(let n of bins){let b=document.createElement('div');b.title=n+' paket';b.style.height=100*n/Math.max(...bins)+'%';$('#netGraph').append(b)}
 $('#map').replaceChildren()
 put('#location',[...new Set(rows.map(x=>x.location))].slice(0,3).join(' • ')+' / PCAP')
 for(let x of new Map(rows.map(x=>[x.location,x])).values()){
 if(!x.pos)continue
 let dot=document.createElement('i');dot.title=x.location;dot.style.left=(180+x.pos[0])/3.6+'%';dot.style.top=(90-x.pos[1])/1.8+'%';$('#map').append(dot)}
})
$('#netSave').onclick=()=>download('Wireshark-Kovan.json',capture)
