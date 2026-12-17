# RED SHOES · 포인트 클라우드(라이다 스캔) 패스를 TouchDesigner 네트워크에 추가
# TD Textport:  exec(open(r'C:/Users/sw321/Desktop/RED_SHOES_TD/tools/td_pointcloud.py',encoding='utf-8').read())
ROOT = r'C:/Users/sw321/Desktop/RED_SHOES_TD'
B = op('/project1/RED_SHOES')

def _rd(rel):
    return open(ROOT + '/' + rel, encoding='utf-8').read()

def _node(t, name, x, y):
    o = B.op(name)
    if o is None:
        o = B.create(t, name)
    o.nodeX, o.nodeY = x, y
    return o

def _menu(par, *cands):
    for c in cands:
        if c in par.menuNames:
            par.val = c
            return True
    for c in cands:
        for i, lab in enumerate(par.menuLabels):
            if c.lower() in lab.lower():
                par.val = par.menuNames[i]
                return True
    return False

# 1) 점 데이터 (1280×1024 float, .toe 안에 잠가서 저장)
pcd = _node(scriptTOP, 'pc_data', -800, 900)
cb = B.op('pc_data_callbacks') or _node(textDAT, 'pc_data_callbacks', -800, 1050)
cb.text = """import numpy as np
def onSetupParameters(scriptOp):
    return
def onPulse(par):
    return
def onCook(scriptOp):
    a = np.load(r'%s/data/pointcloud.npy').astype(np.float32)
    scriptOp.copyNumpyArray(np.ascontiguousarray(a))
    return
""" % ROOT
pcd.par.callbacks = cb
_menu(pcd.par.format, 'rgba32float', '32-bit float (rgba)')
pcd.lock = False
pcd.par.outputresolution = 'custom'
pcd.par.resolutionw, pcd.par.resolutionh = 1280, 1024
pcd.cook(force=True)
# Script TOP 은 잠그면 내용이 사라지므로, Null TOP 에 복사해 잠가서 .toe 안에 저장
nt = B.op('pc_tex') or B.create(nullTOP, 'pc_tex')
nt.nodeX, nt.nodeY = -600, 900
nt.lock = False
nt.inputConnectors[0].connect(pcd)
nt.cook(force=True)
print('pc_tex', nt.width, nt.height)
nt.lock = True

# 2) 재질
m = _node(glslMAT, 'mat_pc', -200, 900)
vd = B.op('mat_pc_vertex') or _node(textDAT, 'mat_pc_vertex', -50, 960)
pd = B.op('mat_pc_pixel') or _node(textDAT, 'mat_pc_pixel', -50, 840)
HEAD = ('#define RS_INSTANCE TDInstanceID()\n#define RS_VIEW uTDMats[TDCameraIndex()].cam\n'
        '#define RS_PROJ uTDMats[TDCameraIndex()].proj\n#define RS_CORNER (TDPos().xy * 2.0)\n')
vd.text = HEAD + _rd('shaders/pc_vert.glsl')
pd.text = _rd('shaders/pc_frag.glsl')
m.par.vdat = vd
m.par.pdat = pd
m.seq.vec.numBlocks = 6
for i, n in enumerate(('uPC', 'uScan', 'uFog', 'uLook', 'uRes', 'uFlow')):
    getattr(m.par, 'vec%dname' % i).val = n
m.par.vec0valuex, m.par.vec0valuey = 1.25, 1.0
m.par.vec2valuez, m.par.vec2valuew = 14.0, 1.0
m.par.vec3valuew = 1.0
m.par.vec4valuex, m.par.vec4valuey = 1280, 720
m.par.vec4valuez, m.par.vec4valuew = 0.75, 0.95
m.par.vec5valuex, m.par.vec5valuey = 0.003, 6.0   # 밝기·크기 배율 (TD 렌더 기준으로 맞춘 값)
m.seq.sampler.numBlocks = 1
m.par.sampler0name = 'sPC'
m.par.sampler0top = nt
_menu(m.par.sampler0filter, 'nearest')
m.par.blending = True
_menu(m.par.srcblend, 'one')
_menu(m.par.destblend, 'one')
m.par.depthtest = False
m.par.depthwriting = False
_menu(m.par.cullface, 'neither', 'none', 'off')

# 3) 지오메트리: 1×1 사각형을 점 개수만큼 인스턴싱
g = _node(geometryCOMP, 'geo_pc', -400, 900)
for c in list(g.children):
    try:
        c.destroy()
    except Exception:
        pass
rect = g.create(rectangleSOP, 'quad')
rect.par.sizex, rect.par.sizey = 1, 1
rect.render = rect.display = True
g.par.material = m
g.par.instancing = True
g.par.instanceop = nt
for p, ch in (('instancetx', 'r'), ('instancety', 'g'), ('instancetz', 'b')):
    try:
        getattr(g.par, p).val = ch
    except Exception as e:
        print('inst par', p, e)

# 3-1) HUD 이미지(스크림)가 잘못된 경로로 잠겨 있으면 다시 읽어서 잠금
for im in B.findChildren(name='img_*', type=moviefileinTOP):
    im.lock = False
    im.par.reloadpulse.pulse()
    im.cook(force=True)
    im.lock = True

# 4) 렌더: 메시 도시 대신 점 구름 + 교통 + 불빛
rc = B.op('render_city')
rc.par.geometry = 'geo_pc geo_traffic geo_lights'

# 5) 런타임 코드 갱신 (쇼 상태는 처음부터 다시)
B.op('rs_core').text = _rd('scripts/rs_core.py')
B.op('ctrl').text = _rd('scripts/rs_td.py')
B.op('ctrl').module.init(force=True)
print('POINTCLOUD OK', m.errors(), m.warnings(), g.errors(), rc.errors())
