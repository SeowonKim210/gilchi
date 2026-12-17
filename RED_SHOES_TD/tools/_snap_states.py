# 막별 화면을 tools/snap/state_*.png 로 저장 (개발·문서용)
B = op('/project1/RED_SHOES')
R = B.par.Root.eval()
m = B.op('ctrl').module
m.reset()
show = m.S['show']
plan = [('IDLE', 0, 90, 'idle'), ('ACT1', 1, 200, 'act1'), ('DEV', 0, 90, 'act1_dev'), ('ACT2', 0, 500, 'act2_p1'),
        ('ACT2B', 0, 1250, 'act2_p2'), ('ACT3', 0, 1000, 'act3')]

def go(i=0):
    B = op('/project1/RED_SHOES'); m = B.op('ctrl').module; show = m.S['show']
    if i > 0:
        B.op('OUT').save(B.par.Root.eval() + '/tools/snap/state_%s.png' % plan[i - 1][3])
    if i >= len(plan):
        m.S['sim_present'] = False
        print('snap states done')
        return
    name, _, wait, tag = plan[i]
    m.S['sim_present'] = True
    if name == 'ACT1':
        show.goto('ACT1')
    elif name == 'DEV':
        show.update(0.016, 'L')
    elif name == 'ACT2':
        show.goto('ACT2')
    elif name == 'ACT2B':
        pass
    elif name == 'ACT3':
        show.goto('ACT3')
    run("op('/project1/RED_SHOES').fetch('snapgo')(%d)" % (i + 1), delayFrames=wait)

B.store('snapgo', go)
go(0)
