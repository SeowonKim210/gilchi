# 막별 스냅샷: 쇼를 각 막으로 보내고 몇 초 뒤 OUT 을 저장 (TD textport 에서 실행)
import builtins
_B = op('/project1/RED_SHOES')
_DIR = r'C:/Users/sw321/Desktop/RED_SHOES_TD/tools/snap'
import os
os.makedirs(_DIR, exist_ok=True)
_sh = builtins._RED_SHOES_STATE['show']
_plan = [('ACT1', 4.0, 'act1_nav'), ('ACT2', 9.0, 'act2_p1'), (None, 22.0, 'act2_p2'), ('ACT3', 20.0, 'act3_line')]
_f = 0
builtins._RED_SHOES_STATE['sim_present'] = True   # 발판 위에 사람이 있는 것으로 가정
for _st, _sec, _nm in _plan:
    if _st:
        run("__import__('builtins')._RED_SHOES_STATE['show'].goto(%r)" % _st, delayFrames=_f + 1)
    _f += int(_sec * 60)
    run("op('/project1/RED_SHOES/OUT').save(%r)" % (_DIR + '/' + _nm + '.png'), delayFrames=_f)
    _f += 30
run("__import__('builtins')._RED_SHOES_STATE['show'].goto('IDLE'); __import__('builtins')._RED_SHOES_STATE.__setitem__('sim_present', False); print('SNAP ACTS DONE')", delayFrames=_f + 5)
print('snap plan frames', _f)
