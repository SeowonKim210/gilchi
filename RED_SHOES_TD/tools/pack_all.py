# 전체 설치 패키지 (TD textport): exec(open(r'C:/Users/sw321/Desktop/RED_SHOES_TD/tools/pack_all.py',encoding='utf-8').read())
import os, zipfile
ROOT = r'C:/Users/sw321/Desktop/RED_SHOES_TD'
OUT = ROOT + '/제출'
TOP = 'RED_SHOES_졸업작품_김서원/'
SKIP_DIRS = {'rec', '제출', 'Backup', '_old', 'snap', '__pycache__', 'pkg'}
zp = OUT + '/RED_SHOES_졸업작품_전체패키지.zip'
n = 0
with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED, allowZip64=True) as z:
    def add(src, arc, store=False):
        global n
        z.write(src, TOP + arc, compress_type=zipfile.ZIP_STORED if store else zipfile.ZIP_DEFLATED); n += 1
    for f in ('1_작품실행.bat', '2_아두이노_업로드.bat', '처음_읽어주세요.txt'):
        add(ROOT + '/tools/pkg/' + f, f)
    add(ROOT + '/RED_SHOES_TD_v5.toe', 'RED_SHOES_TD/RED_SHOES_TD_v5.toe')
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        if os.path.normpath(dp) == os.path.normpath(ROOT):
            fns = [f for f in fns if not f.endswith('.toe')]
        for fn in fns:
            if '.part' in fn or fn.endswith(('.mov', '.log')) or fn.startswith('~'):
                continue
            full = os.path.join(dp, fn)
            add(full, 'RED_SHOES_TD/' + os.path.relpath(full, ROOT).replace('\\', '/'))
    for f in ('RED_SHOES_실행설명서_시스템요구사항.pdf', 'RED_SHOES_제출서.pdf', 'RED_SHOES_최종발표.pptx', 'RED_SHOES_최종발표.pdf'):
        add(OUT + '/' + f, '문서/' + f)
    add(OUT + '/RED_SHOES_소개시연.mp4', '영상/RED_SHOES_소개시연.mp4', store=True)
# 검증: zip 을 다시 열어 손상 여부 확인
with zipfile.ZipFile(zp) as z:
    bad = z.testzip()
print('PACK ALL DONE', n, 'files', round(os.path.getsize(zp) / 1e6, 1), 'MB', 'bad=', bad)
