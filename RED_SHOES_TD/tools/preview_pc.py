"""포인트 클라우드 버전 미리보기 (개발용) — preview.py 의 파이프라인에 점 구름 패스를 끼워 넣음.
사용: python preview_pc.py frames OUTDIR
"""
import os, sys
sys.argv = [sys.argv[0], 'lib'] + sys.argv[2:3] if len(sys.argv) > 2 else [sys.argv[0], 'lib']
import numpy as np, moderngl, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preview as P

ctx = P.ctx
W, H, SS = P.W, P.H, P.SS
VS = """#version 330
in vec2 Q;
uniform mat4 uView; uniform mat4 uProj;
#define RS_INSTANCE gl_InstanceID
#define RS_VIEW uView
#define RS_PROJ uProj
#define RS_CORNER (Q * 2.0)
"""
pc_prog = ctx.program(vertex_shader=VS + P.src('pc_vert.glsl'), fragment_shader=P.FS_SHIM + P.src('pc_frag.glsl'))
quad6 = np.array([-.5, -.5, .5, -.5, .5, .5, -.5, -.5, .5, .5, -.5, .5], 'f4')
qbuf = ctx.buffer(quad6.tobytes())
pc_vao = ctx.vertex_array(pc_prog, [(qbuf, '2f', 'Q')])
arr = np.load(os.path.join(P.ROOT, 'data', 'pointcloud.npy'))
tex_pc = ctx.texture((arr.shape[1], arr.shape[0]), 4, data=arr.astype('f4').tobytes(), dtype='f4')
tex_pc.filter = (moderngl.NEAREST, moderngl.NEAREST)
NPTS = arr.shape[0] * arr.shape[1]
CITY = os.environ.get('RS_CITY', '0') == '1'

_orig_render = P.render

def render(fr):
    # preview.render 를 그대로 쓰되, 건물/바닥/도로 대신 점 구름을 그림
    saved = {k: P.vaos[k] for k in ('ground', 'roads', 'buildings')}
    class Null:
        def render(self, *a, **k):
            pass
    if not CITY:
        for k in saved:
            P.vaos[k] = Null()
    orig_tr = P.vaos['traffic']

    class Hook:
        def render(self, *a, **k):
            view = P.lookat(fr['eye'], fr['target'], fr['fwd'])
            proj = P.perspective(fr['cam']['fov'], W / H, 0.05, 200.0)
            pc_prog['uView'].value = tuple(view.T.flatten())
            pc_prog['uProj'].value = tuple(proj.T.flatten())
            for name in ('uPC', 'uScan', 'uFog', 'uLook'):
                if name in pc_prog:
                    pc_prog[name].value = tuple(fr[name])
            pc_prog['uRes'].value = (W * SS, H * SS, 0.0, 0.0)
            tex_pc.use(0); pc_prog['sPC'].value = 0
            ctx.disable(moderngl.DEPTH_TEST)
            ctx.blend_func = (moderngl.ONE, moderngl.ONE)
            pc_vao.render(moderngl.TRIANGLES, instances=NPTS)
            ctx.enable(moderngl.DEPTH_TEST)
            orig_tr.render(*a, **k)
    P.vaos['traffic'] = Hook()
    try:
        return _orig_render(fr)
    finally:
        P.vaos.update(saved); P.vaos['traffic'] = orig_tr

P.render = render

if __name__ == '__main__':
    OUT = P.OUT
    want = {('IDLE', 1.5): 'idle', ('ACT1', 4.0): 'act1_nav', ('ACT1', 7.2): 'act1_alert',
            ('ACT2', 9.0): 'act2_p1', ('ACT2', 52.0): 'act2_p3', ('ACT3', 8.0): 'act3_rise', ('ACT3', 20.0): 'act3_line'}
    only = os.environ.get('RS_ONLY')
    if only:
        want = {k: v for k, v in want.items() if v in only.split(',')}
    done = set()
    for t, fr in P.scenario():
        for (st, tt), name in want.items():
            if name not in done and fr['state'] == st and fr['st'] >= tt:
                Image.fromarray(render(fr)).save(os.path.join(OUT, name + '.png'))
                done.add(name); print('frame', name, flush=True)
        if len(done) == len(want):
            break
