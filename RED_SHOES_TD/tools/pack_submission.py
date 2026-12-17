# 제출 패키지 만들기 (TD textport): exec(open(r'C:/Users/sw321/Desktop/RED_SHOES_TD/tools/pack_submission.py',encoding='utf-8').read())
import os, zipfile, glob, shutil
ROOT = r'C:/Users/sw321/Desktop/RED_SHOES_TD'
OUT = ROOT + '/제출'
# 1) 영상 조각 합치기
parts = sorted(glob.glob(OUT + '/_parts/vid.part*'))
if parts:
    with open(OUT + '/RED_SHOES_소개시연.mp4', 'wb') as w:
        for p in parts:
            with open(p, 'rb') as r:
                w.write(r.read())
    shutil.rmtree(OUT + '/_parts')
for p in glob.glob(ROOT + '/rec/*.part*'):
    os.remove(p)
# 2) 작품 파일 zip (최신 toe 1개 + 실행에 필요한 에셋/코드)
toes = sorted(glob.glob(ROOT + '/RED_SHOES_TD_v*.toe'), key=os.path.getmtime)
latest = toes[-1]
SKIP_DIRS = {'rec', '제출', 'Backup', '_old', 'snap', '__pycache__'}
zp = OUT + '/RED_SHOES_TD.zip'
n = 0
with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(latest, 'RED_SHOES_TD/' + os.path.basename(latest)); n += 1
    z.write(OUT + '/RED_SHOES_실행설명서_시스템요구사항.pdf', 'RED_SHOES_TD/RED_SHOES_실행설명서_시스템요구사항.pdf'); n += 1
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        if os.path.normpath(dp) == os.path.normpath(ROOT):
            fns = [f for f in fns if not f.endswith('.toe')]
        for fn in fns:
            if fn.endswith(('.part0', '.mov', '.log')) or fn.startswith('~'):
                continue
            full = os.path.join(dp, fn)
            z.write(full, 'RED_SHOES_TD/' + os.path.relpath(full, ROOT).replace('\\', '/')); n += 1
print('PACK DONE', os.path.basename(latest), n, 'files', round(os.path.getsize(zp) / 1e6, 1), 'MB;', sorted(os.listdir(OUT)))
