import sys,pathlib
from pyhanko.pdf_utils.reader import PdfFileReader
from pyhanko.sign.validation import validate_pdf_signature
from pyhanko_certvalidator import ValidationContext
from asn1crypto.x509 import Certificate
def verify(path,cert):
    trusted=Certificate.load(pathlib.Path(cert).read_bytes())
    with open(path,'rb') as f:
        sig,=PdfFileReader(f).embedded_signatures
        status=validate_pdf_signature(sig,signer_validation_context=ValidationContext(trust_roots=[trusted],allow_fetching=False))
        return sig.signer_cert.dump()==trusted.dump() and status.bottom_line and status.coverage.name=='ENTIRE_FILE'
if __name__=='__main__':
    try:ok=verify(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else 'private/kovan.cer')
    except Exception:ok=False
    print('IMZA GECERLI' if ok else 'DOGRULANAMADI')
    sys.exit(0 if ok else 1)
