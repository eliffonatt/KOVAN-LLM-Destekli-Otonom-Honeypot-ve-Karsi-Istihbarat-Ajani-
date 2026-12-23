import io,ipaddress,datetime,hashlib,os
import dpkt,maxminddb
def locate(address):
    if address.is_loopback:return 'Yerel bilgisayar',None
    if not address.is_global or address.is_multicast:return 'Özel veya ayrılmış ağ',None
    label='Genel IP'
    pos=None
    for kind in ['City','ASN']:
        path='GeoLite2-'+kind+'.mmdb'
        if not os.path.exists(path):continue
        with maxminddb.open_database(path) as db:d=db.get(str(address)) or {}
        if kind=='City':
            city=d.get('city',{}).get('names',{}).get('en','')
            country=d.get('country',{}).get('iso_code','')
            loc=d.get('location',{})
            if country:label=country+' '+city+' (tahmini)'
            if 'longitude' in loc and 'latitude' in loc:pos=[loc['longitude'],loc['latitude']]
        elif d.get('autonomous_system_number'):
            label+=' AS'+str(d['autonomous_system_number'])+' '+d.get('autonomous_system_organization','')
    if label=='Genel IP':label+=' • konum bilinmiyor'
    return label,pos
def parse(data,events):
    source=io.BytesIO(data)
    reader=(dpkt.pcapng.Reader if data.startswith(b'\x0a\x0d\x0d\x0a') else dpkt.pcap.Reader)(source)
    link=reader.datalink()
    offsets={0:4,108:4,101:0,12:0,113:16,276:20,228:0}
    if link!=1 and link not in offsets:raise ValueError()
    rows=[];places={};matched=set()
    for i,(stamp,buf) in enumerate(reader,1):
        if i>50000 or len(rows)>=5000:raise ValueError()
        try:
            ip=dpkt.ethernet.Ethernet(buf).data if link==1 else dpkt.ip.IP(buf[offsets[link]:])
            if not isinstance(ip,dpkt.ip.IP) or ip.v!=4 or not isinstance(ip.data,dpkt.tcp.TCP):continue
            tcp=ip.data
        except (dpkt.UnpackError,ValueError,IndexError):continue
        if 9022 not in (tcp.sport,tcp.dport):continue
        incoming=tcp.dport==9022
        port=tcp.sport if incoming else tcp.dport
        address=ipaddress.ip_address(ip.src if incoming else ip.dst)
        if address not in places:
            if len(places)>=100:raise ValueError()
            places[address]=locate(address)
        label,pos=places[address]
        masked=str(address) if address.is_loopback else str(address).rsplit('.',1)[0]+'.x'
        flags=' '.join(f for bit,f in [(2,'SYN'),(16,'ACK'),(8,'PSH'),(1,'FIN'),(4,'RST')] if tcp.flags&bit)
        ts=float(stamp)
        action=''
        if incoming and len(tcp.data) and str(address)=='127.0.0.1' and str(ipaddress.ip_address(ip.dst))=='127.0.0.1':
            for j,e in enumerate(events):
                if j not in matched and e.get('port')==port and abs(ts-e['received'])<2 and e['action'].encode() in tcp.data.splitlines():
                    matched.add(j);action=e['action'];break
        rows.append(dict(frame=i,time=datetime.datetime.fromtimestamp(ts).strftime('%H:%M:%S.%f')[:-3],epoch=ts,peer=masked,location=label,pos=pos,direction='→ 9022' if incoming else '← 9022',port=port,flags=flags,size=len(buf),payload=len(tcp.data),action=action))
    if not rows:raise ValueError()
    return dict(sha256=hashlib.sha256(data).hexdigest(),rows=rows,count=len(rows),matched=len(matched),seconds=round(max(r['epoch'] for r in rows)-min(r['epoch'] for r in rows),4))
