import socket,time
with socket.create_connection(('127.0.0.1',9022),timeout=180) as s:
    print('Yerel istemci portu:',s.getsockname()[1])
    for c in ['whoami','ls','cd arsiv','pwd','ls','cat maas.csv','exit']:
        data=b''
        while not data.endswith(b'$ '):
            piece=s.recv(1024)
            if not piece:raise SystemExit('Oturum kapandi')
            data+=piece
        print(data.decode()+c,flush=True)
        time.sleep(.75)
        s.sendall((c+'\n').encode())
