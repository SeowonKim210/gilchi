"""
RED SHOES · TouchDesigner 네트워크 빌더
TouchDesigner Textport에서 실행:
    exec(open(r'C:/Users/sw321/Desktop/RED_SHOES_TD/tools/build_td.py', encoding='utf-8').read())
/project1/RED_SHOES 를 새로 만듭니다 (있으면 지우고 다시).
"""
import os, json

ROOT = r'C:/Users/sw321/Desktop/RED_SHOES_TD'
W, H = 1280, 720
LOG = []


def log(*a):
    LOG.append(' '.join(str(x) for x in a))


def setmenu(par, *cands):
    names = list(par.menuNames)
    labels = [l.lower() for l in par.menuLabels]
    for c in cands:
        c = c.lower()
        for n, l in zip(names, labels):
            if n.lower() == c or l == c:
                par.val = n
                return n
    for c in cands:
        c = c.lower()
        for n, l in zip(names, labels):
            if c in n.lower() or c in l:
                par.val = n
                return n
    log('setmenu FAIL', par.owner.name, par.name, cands, names)
    return None


def fexpr(par, rel):
    """작품 폴더 기준 상대 경로 (폴더를 옮겨도 동작)"""
    par.expr = "op('/project1/RED_SHOES').par.Root + '/%s'" % rel


def read(rel):
    with open(ROOT + '/' + rel, encoding='utf-8') as f:
        return f.read()


VHEAD = '#define RS_UV uv[0]\n#define RS_N N\n#define RS_CAMINV uTDMats[TDCameraIndex()].camInverse\n'

root = op('/project1')
old = root.op('RED_SHOES')
if old is not None:
    old.destroy()
for n in ('moviefilein1', 'displace1', 'geo1', 'out1', 'chopto1', 'noise1', 'text1', 'cam1', 'light1', 'render1', 'constant1'):
    o = root.op(n)
    if o is not None and o.valid:
        try:
            o.destroy()
        except Exception:
            pass

B = root.create(baseCOMP, 'RED_SHOES')
B.nodeX, B.nodeY = 0, 0
B.color = (0.75, 0.12, 0.12)

# ------------------------------------------------------------------ 컨트롤 파라미터
pg = B.appendCustomPage('RED SHOES')
def P(kind, name, label, val, **kw):
    g = getattr(pg, 'append' + kind)(name, label=label)
    p = g[0]
    if kind in ('Float', 'Int') and 'rng' in kw:
        p.normMin, p.normMax = kw['rng']
    p.default = val
    p.val = val
    return p
rootp = P('Folder', 'Root', '작품 폴더', ROOT)
# 작품 폴더: .toe 가 있는 폴더에 geo/buildings.obj 가 있으면 그 폴더, 아니면 바탕화면 RED_SHOES_TD (폴더를 옮겨도 동작)
rootp.expr = "project.folder if __import__('os').path.isfile(project.folder + '/geo/buildings.obj') else %r" % ROOT
P('Toggle', 'Webcam', '웹캠 발 감지', True)
P('Toggle', 'Mirror', '웹캠 좌우 반전', False)
P('Float', 'Footthresh', '발 감지 민감도(낮을수록 민감)', 0.08, rng=(0.0, 0.4))
P('Float', 'Roitop', '감지 영역 위(0~1)', 0.0, rng=(0, 1))
P('Float', 'Roibottom', '감지 영역 아래(0~1)', 1.0, rng=(0, 1))
P('Toggle', 'Serialactive', '아두이노 연결', False)
P('Str', 'Serialport', '아두이노 포트', 'COM3')
P('Toggle', 'Livedata', '실시간 도시데이터', True)
P('Str', 'Apikey', '서울 열린데이터 인증키', 'sample')
P('Float', 'Datainterval', '데이터 갱신(초)', 300.0, rng=(60, 900))
P('Float', 'Volume', '음량', 0.8, rng=(0, 1))
P('Int', 'Monitor', '출력 모니터 번호', 0, rng=(0, 3))

def node(t, name, x, y, parent=B):
    o = parent.create(t, name)
    o.nodeX, o.nodeY = x, y
    return o

# ------------------------------------------------------------------ 데이터 텍스처 (Script TOP)
SCRIPT_CB = """import numpy
def onSetupParameters(scriptOp):
    return
def onPulse(par):
    return
def onCook(scriptOp):
    arr = scriptOp.parent().fetch('%s', None)
    if arr is not None:
        scriptOp.copyNumpyArray(arr)
    return
"""
for name, key, x in (('path_data', 'rs_pathdata', -800), ('traffic_data', 'rs_trafficdata', -600)):
    s = node(scriptTOP, name, x, 600)
    cb = B.op(name + '_callbacks')
    if cb is None:
        cb = node(textDAT, name + '_callbacks', x, 750)
        s.par.callbacks = cb
    cb.text = SCRIPT_CB % key
    setmenu(s.par.format, 'rgba32float', '32-bit float (rgba)', '32')
    s.par.outputresolution = 'custom'
    s.par.resolutionw, s.par.resolutionh = 8, 2

# ------------------------------------------------------------------ 지오메트리 + 재질
GEO = [
    # name, vert, frag, blend('over'|'add'), depthtest, depthwrite, vecs, samplers
    ('ground', 'common_vert.glsl', 'ground_frag.glsl', 'over', True, True, ['uLook', 'uFog', 'uBg'], []),
    ('roads', 'common_vert.glsl', 'roads_frag.glsl', 'over', True, False, ['uLook', 'uFog', 'uBg'], []),
    ('buildings', 'common_vert.glsl', 'buildings_frag.glsl', 'over', True, True, ['uLook', 'uFog', 'uBg'], []),
    ('traffic', 'common_vert.glsl', 'traffic_frag.glsl', 'add', True, False, ['uTraffic'], [('sTraffic', 'traffic_data')]),
    ('lights', 'lights_vert.glsl', 'lights_frag.glsl', 'add', False, False, ['uLight'], []),
    ('paths', 'common_vert.glsl', 'paths_frag.glsl', 'add', False, False, ['uPath'], [('sPathData', 'path_data')]),
]
y = 300
for name, vs, fs, blend, dtest, dwrite, vecs, samps in GEO:
    g = node(geometryCOMP, 'geo_' + name, -400, y)
    for c in list(g.children):
        try:
            c.destroy()
        except Exception:
            pass
    f = g.create(fileinSOP, 'file')
    fexpr(f.par.file, 'geo/' + name + '.obj')
    f.render = True
    f.display = True
    f.cook(force=True)
    if f.numPoints > 0:
        f.lock = True          # 지오메트리를 .toe 안에 저장 (외부 파일 없이도 열림)
    else:
        log('geo empty', name)
    m = node(glslMAT, 'mat_' + name, -200, y)
    vd = B.op('mat_' + name + '_vertex') or node(textDAT, 'mat_' + name + '_vertex', -50, y + 60)
    pd = B.op('mat_' + name + '_pixel') or node(textDAT, 'mat_' + name + '_pixel', -50, y - 60)
    vd.text = VHEAD + read('shaders/' + vs)
    pd.text = VHEAD + read('shaders/' + fs)
    m.par.vdat = vd
    m.par.pdat = pd
    m.seq.vec.numBlocks = max(1, len(vecs))
    for i, vn in enumerate(vecs):
        getattr(m.par, 'vec%dname' % i).val = vn
    if samps:
        m.seq.sampler.numBlocks = len(samps)
        for i, (sn, top) in enumerate(samps):
            getattr(m.par, 'sampler%dname' % i).val = sn
            getattr(m.par, 'sampler%dtop' % i).val = top
            setmenu(getattr(m.par, 'sampler%dfilter' % i), 'nearest')
    m.par.blending = True
    setmenu(m.par.srcblend, 'one')
    if blend == 'add':
        setmenu(m.par.destblend, 'one')
    else:
        setmenu(m.par.destblend, 'oneminussrca', 'one minus source alpha', 'omsrca')
    m.par.depthtest = dtest
    m.par.depthwriting = dwrite
    setmenu(m.par.cullface, 'neither', 'none', 'off')
    g.par.material = m
    y -= 180

# ------------------------------------------------------------------ 카메라 · 렌더
cam = node(cameraCOMP, 'cam', -400, 500)
cam.par.near, cam.par.far = 0.05, 300.0
cam.par.fov = 60
for c in list(cam.children):
    try:
        c.destroy()
    except Exception:
        pass

def render(name, geos, x, yy):
    r = node(renderTOP, name, x, yy)
    r.par.camera = 'cam'
    r.par.geometry = ' '.join('geo_' + g for g in geos)
    r.par.lights = ''
    r.par.outputresolution = 'custom'
    r.par.resolutionw, r.par.resolutionh = W, H
    r.par.bgcolora = 0.0
    r.par.bgcolorr = r.par.bgcolorg = r.par.bgcolorb = 0.0
    setmenu(r.par.antialias, '8x', '4x')
    setmenu(r.par.format, 'rgba16float', '16-bit float (rgba)', '16-bit float')
    return r

r_city = render('render_city', ['ground', 'roads', 'buildings', 'traffic', 'lights'], 200, 300)
r_paths = render('render_paths', ['paths'], 200, 100)

bg = node(glslTOP, 'bg', 200, 500)
bgd = B.op('bg_pixel') or node(textDAT, 'bg_pixel', 200, 650)
bgd.text = read('shaders/bg_top.glsl')
bg.par.pixeldat = bgd
bg.par.outputresolution = 'custom'
bg.par.resolutionw, bg.par.resolutionh = W, H
setmenu(bg.par.format, 'rgba16float', '16-bit float (rgba)', '16-bit float')
bg.seq.vec.numBlocks = 2
bg.par.vec0name = 'uBgCol'
bg.par.vec1name = 'uGrade'

over = node(overTOP, 'scene_over', 400, 400)
over.inputConnectors[0].connect(r_city)
over.inputConnectors[1].connect(bg)
scene = node(compositeTOP, 'scene', 600, 300)
scene.inputConnectors[0].connect(over)
scene.inputConnectors[1].connect(r_paths)
setmenu(scene.par.operand, 'add')
setmenu(scene.par.format, 'rgba16float', '16-bit float (rgba)', '16-bit float')

# 블룸
th = node(glslTOP, 'bloom_thresh', 800, 200)
thd = B.op('bloom_thresh_pixel') or node(textDAT, 'bloom_thresh_pixel', 800, 50)
thd.text = read('shaders/bloom_thresh_top.glsl')
th.par.pixeldat = thd
th.inputConnectors[0].connect(scene)
setmenu(th.par.format, 'rgba16float', '16-bit float (rgba)', '16-bit float')
th.seq.vec.numBlocks = 1
th.par.vec0name = 'uThresh'
th.par.vec0valuex = 0.55
th.par.vec0valuey = 1.0
bl1 = node(blurTOP, 'bloom_blur1', 1000, 250)
bl1.inputConnectors[0].connect(th)
bl1.par.size = 10
bl2 = node(blurTOP, 'bloom_blur2', 1000, 150)
bl2.inputConnectors[0].connect(th)
bl2.par.size = 40
try:
    setmenu(bl2.par.preshrink, '2', '1')
except Exception:
    pass
bloom = node(compositeTOP, 'bloom', 1200, 200)
bloom.inputConnectors[0].connect(bl1)
bloom.inputConnectors[1].connect(bl2)
setmenu(bloom.par.operand, 'add')

# ------------------------------------------------------------------ HUD
import sys
if ROOT + '/scripts' not in sys.path:
    sys.path.insert(0, ROOT + '/scripts')
import importlib, rs_hud
importlib.reload(rs_hud)

hud_layers = []
hx, hy = 2300, 900

def image_layer(name, file, yy):
    mf = node(moviefileinTOP, 'img_' + name, hx, yy)
    fexpr(mf.par.file, 'images/' + file)
    mf.cook(force=True)
    mf.lock = True             # 이미지를 .toe 안에 저장
    lv = node(levelTOP, 'lv_' + name, hx + 160, yy)
    lv.inputConnectors[0].connect(mf)
    lv.par.opacity = 0.0
    return lv

for nm in ('scrim_top', 'scrim_card', 'scrim_center'):
    hud_layers.append(image_layer(nm, nm + '.png', hy)); hy -= 120
for i in range(1, 4):
    hud_layers.append(image_layer('persona_%d' % i, 'persona_card_%d.png' % i, hy)); hy -= 120

def text_top(name, txt, x, yy, size, weight, align, col):
    t = node(textTOP, name, hx, hy)
    t.par.outputresolution = 'custom'
    t.par.resolutionw, t.par.resolutionh = W, H
    t.par.text = txt
    if weight == 'CJK':
        t.par.font = rs_hud.CJK_FONT_TD
    else:
        fexpr(t.par.fontfile, rs_hud.FONT_FILES.get(weight, 'fonts/Pretendard-%s.otf' % weight))
    setmenu(t.par.fontsizexunit, 'pixels', 'px')
    t.par.fontsizex = size
    try:
        t.par.keepfontratio = True
    except Exception:
        pass
    setmenu(t.par.alignx, align)
    setmenu(t.par.aligny, 'center')
    setmenu(t.par.positionunit, 'pixels', 'px')
    # 위치: 기준점 → Text TOP은 정렬 기준점이 이미지 가장자리/가운데. 아래에서 보정
    t.par.positionx = {'left': x, 'center': x - W / 2, 'right': x - W}[align]
    t.par.positiony = H / 2 - yy
    t.par.fontcolorr, t.par.fontcolorg, t.par.fontcolorb = col
    t.par.fontalpha = 0.0
    t.par.bgalpha = 0.0
    return t

for k in rs_hud.ORDER:
    x, yy, size, wgt, al, col = rs_hud.LAYOUT[k]
    hud_layers.append(text_top('hud_' + k, k, x, yy, size, wgt, al, col)); hy -= 120
hud_layers.append(text_top('hud_debug', '', 1240, 70, 12, 'Medium', 'right', (0.6, 1.0, 0.6))); hy -= 120

hud = node(compositeTOP, 'hud', hx + 450, 300)
for l in reversed(hud_layers):
    l.outputConnectors[0].connect(hud)
setmenu(hud.par.operand, 'over')
hud.par.outputresolution = 'custom'
hud.par.resolutionw, hud.par.resolutionh = W, H

# ------------------------------------------------------------------ 최종
post = node(glslTOP, 'post', 1400, 300)
pdx = B.op('post_pixel') or node(textDAT, 'post_pixel', 1400, 150)
pdx.text = read('shaders/post_top.glsl')
post.par.pixeldat = pdx
post.par.outputresolution = 'custom'
post.par.resolutionw, post.par.resolutionh = W, H
tilt = node(glslTOP, 'tiltshift', 1200, 400)
tsd = B.op('tiltshift_pixel') or node(textDAT, 'tiltshift_pixel', 1200, 550)
tsd.text = read('shaders/tiltshift_top.glsl')
tilt.par.pixeldat = tsd
tilt.inputConnectors[0].connect(scene)
setmenu(tilt.par.format, 'rgba16float', '16-bit float (rgba)', '16-bit float')
tilt.seq.vec.numBlocks = 1
tilt.par.vec0name = 'uTilt'
post.inputConnectors[0].connect(tilt)
post.inputConnectors[1].connect(bloom)
post.inputConnectors[2].connect(hud)
post.seq.vec.numBlocks = 2
post.par.vec0name = 'uGrade'
post.par.vec1name = 'uFade'
out = node(nullTOP, 'OUT', 1600, 300)
out.inputConnectors[0].connect(post)
out.viewer = True

win = node(windowCOMP, 'window', 1800, 300)
win.par.winop = out
win.par.borders = False
try:
    win.par.closeescape = True
except Exception:
    pass
try:
    win.par.monitor.expr = "parent().par.Monitor"
except Exception:
    pass
try:
    setmenu(win.par.size, 'fill', 'fill monitor', 'monitor')
except Exception:
    pass

# ------------------------------------------------------------------ 웹캠 발 감지
vin = node(videodeviceinTOP, 'cam_in', -1200, 1200)
vin.par.active.expr = 'parent().par.Webcam'
sm = node(resolutionTOP, 'cam_small', -1000, 1200)
sm.inputConnectors[0].connect(vin)
sm.par.outputresolution = 'custom'
sm.par.resolutionw, sm.par.resolutionh = 192, 108
mono = node(monochromeTOP, 'cam_mono', -800, 1200)
mono.inputConnectors[0].connect(sm)
cache = node(cacheTOP, 'bg_cache', -800, 1050)
cache.inputConnectors[0].connect(mono)
cache.par.cachesize = 1
cache.par.active = True
diff = node(compositeTOP, 'cam_diff', -600, 1150)
diff.inputConnectors[0].connect(mono)
diff.inputConnectors[1].connect(cache)
setmenu(diff.par.operand, 'difference')
gain = node(levelTOP, 'cam_gain', -400, 1150)
gain.inputConnectors[0].connect(diff)
gain.par.brightness1 = 3.0
crop = node(cropTOP, 'cam_roi', -200, 1150)
crop.inputConnectors[0].connect(gain)
crop.par.cropbottom.expr = '1 - parent().par.Roibottom'
crop.par.croptop.expr = '1 - parent().par.Roitop'
zones = node(resolutionTOP, 'cam_zones', 0, 1150)
zones.inputConnectors[0].connect(crop)
zones.par.outputresolution = 'custom'
zones.par.resolutionw, zones.par.resolutionh = 3, 1
try:
    zones.par.highqualresize = True
except Exception:
    pass
fc = node(toptoCHOP, 'foot_chop', 200, 1150)
fc.par.top = zones

camvis = node(resolutionTOP, 'cam_vis', 200, 1000)
camvis.inputConnectors[0].connect(gain)
camvis.par.outputresolution = 'custom'
camvis.par.resolutionw, camvis.par.resolutionh = W, H
lvcam = node(levelTOP, 'lv_camdebug', 400, 1000)
lvcam.inputConnectors[0].connect(camvis)
lvcam.par.opacity = 0.0
hud.inputConnectors[len(hud.inputs)].connect(lvcam) if False else lvcam.outputConnectors[0].connect(hud)

kb = node(keyboardinCHOP, 'keys', -1500, 650)
kb.par.keys = 'a s d space n i b w g'

ser = node(serialDAT, 'serial', -1500, 500)
ser.par.port.expr = 'parent().par.Serialport'
ser.par.active.expr = 'parent().par.Serialactive'
try:
    ser.par.baudrate = 9600
except Exception:
    pass

# ------------------------------------------------------------------ 사운드
sounds = ['bgm_idle', 'bgm_act1', 'bgm_act2', 'bgm_act3', 'sfx_deviate', 'sfx_card', 'sfx_turn_L', 'sfx_turn_R', 'chime',
          'v_start', 'v_deviate', 'v_noreroute', 'v_arrive']
ax, ay = 400, -300
srcs = []
for sname in sounds:
    path = ROOT + '/audio/' + sname + '.wav'
    a = node(audiofileinCHOP, 'a_' + sname, ax, ay)
    fexpr(a.par.file, 'audio/' + sname + '.wav')
    if sname.startswith('bgm'):
        a.par.play = True
        setmenu(a.par.repeat, 'on', 'loop')
        a.par.volume = 0.0
    else:
        a.par.play = False
        setmenu(a.par.repeat, 'off', 'once')
        a.par.volume = 0.9
    srcs.append(a)
    ay -= 120
amerge = node(mathCHOP, 'audio_mix', 1000, -500)
setmenu(amerge.par.chopop, 'add')
for a in srcs:
    a.outputConnectors[0].connect(amerge)
aout = node(audiodeviceoutCHOP, 'audio_out', 1200, -500)
aout.inputConnectors[0].connect(amerge)

# ------------------------------------------------------------------ 컨트롤러
ctrl = node(textDAT, 'ctrl', -1500, -300)
ctrl.text = read('scripts/rs_td.py')                  # 런타임: TouchDesigner 연결
core = node(textDAT, 'rs_core', -1500, -450)
core.text = read('scripts/rs_core.py')                # 쇼 로직: 상태 머신·카메라·연출
hudm = node(textDAT, 'rs_hud', -1500, -600)
hudm.text = read('scripts/rs_hud.py')                 # HUD 배치표
rj = node(textDAT, 'routes_json', -1300, -450)
rj.text = read('data/routes.json')                    # 경로·갈림길 데이터
cj = node(textDAT, 'citydata_cache', -1300, -600)
try:
    cj.text = read('data/citydata_live.json')
except Exception:
    cj.text = read('data/citydata_sample.json')
ex = node(executeDAT, 'ctrl_exec', -1300, -300)
ex.text = """# 매 프레임 쇼 진행
def onStart():
    op('ctrl').module.init(force=True)
    return
def onFrameStart(frame):
    try:
        op('ctrl').module.tick()
    except Exception:
        import traceback, time
        if frame % 120 == 0:
            open(parent().par.Root.eval() + '/tools/runtime_err.txt', 'w', encoding='utf-8').write(time.strftime('%H:%M:%S ') + traceback.format_exc())
    return
"""
ex.par.framestart = True
ex.par.start = True
ex.par.active = True

note = node(textDAT, 'README', -1500, -150)
note.text = read('scripts/rs_td.py').split('"""')[1]

# ------------------------------------------------------------------ 네트워크 정리: 단계별 상자
BOXES = [
    ('① 입력 · 웹캠 발 감지 (왼·가운데·오른쪽 3분할)', -1260, 960, 1820, 380, (0.20, 0.35, 0.55)),
    ('② 아두이노(Serial DAT) · 키보드', -1560, 420, 280, 380, (0.55, 0.20, 0.20)),
    ('③ 쇼 컨트롤러 · 스크립트 DAT', -1560, -720, 500, 680, (0.45, 0.30, 0.15)),
    ('④ 3D 도시 · 지오메트리와 GLSL 재질', -860, -720, 900, 1560, (0.20, 0.40, 0.30)),
    ('⑤ 렌더 · 블룸 · 최종 합성 → OUT', 140, 0, 1780, 720, (0.35, 0.25, 0.50)),
    ('⑥ HUD · 글자와 페르소나 카드', 2240, -2780, 620, 3800, (0.30, 0.30, 0.30)),
    ('⑦ 사운드', 340, -1900, 1000, 1700, (0.20, 0.30, 0.45)),
]
for i, (title, x, yy, w, h, col) in enumerate(BOXES):
    try:
        a = B.create(annotateCOMP, 'box_%d' % (i + 1))
        try:
            setmenu(a.par.Mode, 'networkbox', 'network box')
        except Exception:
            pass
        a.par.Titletext = title
        a.nodeX, a.nodeY = x, yy
        a.nodeWidth, a.nodeHeight = w, h
        try:
            a.par.Backcolorr, a.par.Backcolorg, a.par.Backcolorb = col
        except Exception:
            pass
    except Exception as e:
        log('annotate fail', repr(e))

# /project1 에서 RED_SHOES 노드가 바로 결과 화면을 보여주도록
try:
    B.par.opviewer = 'OUT'
    B.viewer = True
    B.nodeWidth, B.nodeHeight = 640, 380
except Exception as e:
    log('viewer', repr(e))

open(ROOT + '/tools/build_log.txt', 'w', encoding='utf-8').write('\n'.join(LOG) + '\nBUILD DONE\n')
print('RED SHOES build done', len(LOG), 'warnings')
for l in LOG:
    print(l)
