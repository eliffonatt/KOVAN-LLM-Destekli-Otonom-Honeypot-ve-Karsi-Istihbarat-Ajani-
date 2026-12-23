import io,dpkt,socket,time,network,ipaddress
def fixture(writer,port=51432,ts=None):
    b=io.BytesIO()
    w=writer(b,linktype=0)
    t=time.time() if ts is None else ts
    for i,(flag,payload) in enumerate([(2,b''),(18,b''),(16,b''),(24,b'whoami\n')]):
        tcp=dpkt.tcp.TCP(sport=9022 if i==1 else port,dport=port if i==1 else 9022,flags=flag,data=payload)
        ip=dpkt.ip.IP(src=socket.inet_aton('127.0.0.1'),dst=socket.inet_aton('127.0.0.1'),p=6,data=tcp)
        w.writepkt(b'\x02\0\0\0'+bytes(ip),ts=t+.01*i)
    return b.getvalue()
if __name__=='__main__':
    for fmt in [dpkt.pcap.Writer,dpkt.pcapng.Writer]:
        t=time.time()
        data=fixture(fmt,ts=t)
        e=dict(action='whoami',received=t,port=51432)
        r=network.parse(data,[e])
        assert r['matched']==1 and r['count']==4 and r['rows'][1]['flags']=='SYN ACK'
        assert not network.parse(data,[dict(e,port=43210)])['matched']
        assert not network.parse(data,[dict(e,received=t-4)])['matched']
        print(fmt,'OK')
    assert network.locate(ipaddress.ip_address('192.168.1.1'))[1] is None
