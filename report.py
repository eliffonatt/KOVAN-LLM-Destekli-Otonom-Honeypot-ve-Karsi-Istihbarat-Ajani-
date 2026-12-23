import io,os,hashlib
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.sign import signers
import vault,engine
fm.registerFont(TTFont('Lab',os.path.join(os.environ.get('WINDIR','C:/Windows'),'Fonts','arial.ttf') if os.name=='nt' else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
def pdf(rows,analysis):
    buf=io.BytesIO()
    c=Canvas(buf,pagesize=(595,842))
    e=rows[-1]
    navy='#11273e'
    teal='#087c74'
    def text(x,y,t,n=10,col=navy):
        c.setFillColor(HexColor(col));c.setFont('Lab',n);c.drawString(x,y,str(t))
    def head():
        c.setFillColor(HexColor(navy));c.rect(0,754,595,88,fill=1,stroke=0)
        text(34,804,'KOVAN    /    OTURUM RAPORU',18,'#ffffff')
        text(34,775,e['sid']+'     •     '+e['time']+'     •     '+e['ip']+'  (yerel)',10,'#72efd0')
        text(34,32,'BİL409    /    AES-GCM ve HMAC denetimi başarılı     •     Yerel imzalı belge',9,teal)
        text(529,32,c.getPageNumber())
    def wrap(y,line):
        part=''
        for ch in line:
            if fm.stringWidth(part+ch,'Lab',10)>516 or ch=='\n':
                text(34,y,part);y-=15;part=''
            if ch!='\n':part+=ch
        text(34,y,part)
        return y-19
    head()
    text(34,712,f"{e['risk']}/100    {engine.level(e['risk'])}",21,teal)
    text(330,713,f"{len(rows)} olay   /   {engine.cities[e['city']][0]}",12)
    text(34,684,'Risk gelişimi • 0–100')
    c.setStrokeColor(HexColor(teal));c.setLineWidth(2)
    x,y=35,596
    for j,r in enumerate(rows,1):
        a,b=35+520*j/len(rows),596+r['risk']*.72
        c.line(x,y,a,b);x,y=a,b
    text(34,559,'Gözlem ve öneri',14,teal)
    y=wrap(536,engine.basic(rows))
    y=wrap(y,analysis or 'Model yorumu alınmadı.')
    text(34,y-5,'İmza sertifikası • SHA-256',10,teal)
    text(34,y-21,hashlib.sha256(vault.signer.signing_cert.dump()).hexdigest(),9)
    y-=53
    for i,r in enumerate(rows):
        if y<80:c.showPage();head();y=722
        if not i or y==722:
            text(34,y,'Saat              Girdi                           Gözlem                              Teknik         Katkı     Risk',10,teal);y-=21
        for x,val in zip((34,106,230,391,465,523),(r['time'][11:19],r['action'],r['reason'],r['tech'],'+'+str(r['points']),r['risk'])):text(x,y,val,9)
        y-=19
    c.save();buf.seek(0)
    return signers.sign_pdf(IncrementalPdfFileWriter(buf),signers.PdfSignatureMetadata(field_name='Kovan',md_algorithm='sha256'),signer=vault.signer).getvalue()
