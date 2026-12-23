import os,hashlib,hmac,json,sqlite3,threading,datetime
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import hashes,serialization as ser
from cryptography import x509
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.exceptions import InvalidTag
from pyhanko.sign import signers
root=Path('private')
root.mkdir(mode=0o700,exist_ok=True)
file=root/'vault.bin'
lock=threading.RLock()
def derive(p,s):
    return hashlib.pbkdf2_hmac('sha256',p.encode(),s,600000)
def seal(key,data,aad):
    n=os.urandom(12)
    return n+AESGCM(key).encrypt(n,data,aad)
def read(p):
    raw=file.read_bytes()
    return AESGCM(derive(p,raw[:16])).decrypt(raw[16:28],raw[28:],b'Kovan3')
def create(p):
    if len(p)<10: raise ValueError('En az 10 karakter kullanın.')
    salt=os.urandom(16)
    key=rsa.generate_private_key(public_exponent=65537,key_size=3072)
    name=x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,'Kovan V4 Lab')])
    now=datetime.datetime.now(datetime.timezone.utc)
    cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
        .serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=5))
        .not_valid_after(now+datetime.timedelta(days=730)).add_extension(x509.KeyUsage(True,True,False,False,False,False,False,None,None),True).sign(key,hashes.SHA256()))
    data=os.urandom(64)+pkcs12.serialize_key_and_certificates(b'kovan',key,cert,None,ser.NoEncryption())
    with file.open('xb') as f:f.write(salt+seal(derive(p,salt),data,b'Kovan3'))
def unlock(p):
    global raw,signer,db
    raw=read(p)
    signer=signers.SimpleSigner.load_pkcs12_data(raw[64:],other_certs=[],passphrase=None)
    (root/'kovan.cer').write_bytes(signer.signing_cert.dump())
    db=sqlite3.connect(root/'log.db',check_same_thread=False)
    db.execute('CREATE TABLE IF NOT EXISTS log(id INTEGER PRIMARY KEY,body BLOB,tag BLOB)')
def auth(p):
    try:return hmac.compare_digest(raw,read(p))
    except InvalidTag:return False
def tag(prev,b):return hmac.digest(raw[32:64],prev+b,'sha256')
def append(item):
    with lock,db:
        last=db.execute('select tag from log order by id desc limit 1').fetchone()
        prev=last[0] if last else b''
        b=seal(raw[:32],json.dumps(item,ensure_ascii=False).encode(),prev)
        db.execute('insert into log(body,tag) values(?,?)',(b,tag(prev,b)))
def load(change=False):
    prev=b''
    out=[]
    with lock:
        for b,t in db.execute('select body,tag from log order by id'):
            if change:b=b[:-1]+bytes([b[-1]^1])
            if not hmac.compare_digest(t,tag(prev,b)):raise InvalidTag
            out.append(json.loads(AESGCM(raw[:32]).decrypt(b[:12],b[12:],prev)))
            prev=t
    return out
