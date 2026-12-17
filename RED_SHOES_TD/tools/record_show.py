# 전체 쇼 1회 녹화 (TD textport):  exec(open(r'C:/Users/sw321/Desktop/RED_SHOES_TD/tools/record_show.py',encoding='utf-8').read())
import builtins, os
B = op('/project1/RED_SHOES')
S = builtins._RED_SHOES_STATE
ROOT = r'C:/Users/sw321/Desktop/RED_SHOES_TD'
os.makedirs(ROOT + '/rec', exist_ok=True)
OUTFILE = ROOT + '/rec/RED_SHOES_full.mov'

rec = B.op('rec') or B.create(moviefileoutTOP, 'rec')
rec.nodeX, rec.nodeY = B.op('OUT').nodeX + 200, B.op('OUT').nodeY
rec.inputConnectors[0].connect(B.op('OUT'))
rec.par.type = 'movie'
for c in ('mjpa', 'motionjpega', 'mjpeg'):
    try:
        rec.par.videocodec = c
        break
    except Exception:
        pass
try:
    rec.par.quality = 0.85
except Exception:
    pass
ao = B.op('audio_out')
src = ao.inputs[0] if ao and ao.inputs else None
if src is not None:
    rec.par.audiochop = src.path
for c in ('pcm16', 'pcm', 'uncompressed', 'aac'):
    try:
        rec.par.audiocodec = c
        break
    except Exception:
        pass
op('/').time.play = True          # 타임라인이 멈춰 있으면 쇼가 진행되지 않음
B.time.play = True
rec.par.file = OUTFILE
rec.par.record = False

# 발 입력 시뮬레이션 (1막 이탈 3번)
sh = S['show']
if not getattr(sh, '_rec_patched', False):
    _orig = type(sh).update
    def _upd(dt, foot=None, keys=(), _o=_orig, _s=sh):
        f = S.get('force_foot')
        return _o(_s, dt, f if f else foot, keys)
    sh.update = _upd
    sh._rec_patched = True
S['force_foot'] = None

def _r(code, sec):
    run(code, delayFrames=max(1, int(sec * 60)))

G = "__import__('builtins')._RED_SHOES_STATE"
sh.goto('IDLE')
S['sim_present'] = False
_r("op('/project1/RED_SHOES/rec').par.record = True; print('REC START')", 0.5)
_r(G + ".__setitem__('sim_present', True)", 4.0)          # IDLE 4초 후 사람 등장
t0 = 4.0 + 2.0                                           # ACT1 시작 시점
for k, (sec, side) in enumerate([(7.0, 'L'), (13.0, 'R'), (19.0, 'L')]):
    _r(G + ".__setitem__('force_foot', %r)" % side, t0 + sec)
    _r(G + ".__setitem__('force_foot', 'S')", t0 + sec + 0.6)
_r(G + ".__setitem__('force_foot', None)", t0 + 21.0)
TOTAL = t0 + 19.0 + 3.6 + 3 * (2.6 + 17.0 + 1.4) + 44.0 + 4.0
_r("op('/project1/RED_SHOES/rec').par.record = False; " + G + ".__setitem__('sim_present', False); print('REC DONE')", TOTAL)
print('recording scheduled, seconds:', round(TOTAL, 1), 'audio:', src.path if src is not None else None, 'codec:', rec.par.videocodec.eval(), rec.par.audiocodec.eval(), 'play', op('/').time.play)
