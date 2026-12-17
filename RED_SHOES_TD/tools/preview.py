"""
RED SHOES · 오프라인 미리보기 렌더러 (개발용)
TouchDesigner와 같은 셰이더·같은 쇼 로직(rs_core)으로 프레임/영상을 렌더합니다.
사용:  python preview.py frames   → prev/*.png (막별 스틸)
       python preview.py video    → prev/preview.mp4 (자동 시나리오)
"""
import os, sys, json, math, subprocess
import numpy as np
import moderngl, cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import rs_core, rs_hud

OUT = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/prev'
os.makedirs(OUT, exist_ok=True)
W, H = 1280, 720
SS = int(os.environ.get('RS_SS', '2'))   # 슈퍼샘플

ctx = moderngl.create_standalone_context(backend='egl')

VS_SHIM = """#version 330
in vec3 P; in vec3 N; in vec3 T;
uniform mat4 uMVP; uniform mat4 uCamInv;
vec3 TDPos(){ return P; }
vec4 TDDeform(vec3 p){ return vec4(p, 1.0); }
vec3 TDDeformNorm(vec3 n){ return n; }
vec4 TDWorldToProj(vec4 w){ return uMVP * w; }
#define RS_UV T
#define RS_N N
#define RS_CAMINV uCamInv
"""
FS_SHIM = """#version 330
#define TDCheckDiscard()
#define TDAlphaTest(a)
#define TDOutputSwizzle(c) (c)
"""
TOP_SHIM = """#version 330
in vec2 vUV2;
struct TDOI { vec4 res; };
uniform TDOI uTDOutputInfo;
#define vUV vec3(vUV2, 0.0)
uniform sampler2D sTD2DInputs[3];
#define TDOutputSwizzle(c) (c)
"""
QUAD_VS = """#version 330
in vec2 pos; out vec2 vUV2;
void main(){ vUV2 = pos * 0.5 + 0.5; gl_Position = vec4(pos, 0.0, 1.0); }
"""

def src(name):
    return open(os.path.join(ROOT, 'shaders', name), encoding='utf-8').read()

def load_obj(name):
    v, vt, vn, f = [], [], [], []
    with open(os.path.join(ROOT, 'geo', name)) as fh:
        for line in fh:
            c = line[:2]
            if c == 'v ':
                v.append(line[2:])
            elif c == 'vt':
                vt.append(line[3:])
            elif c == 'vn':
                vn.append(line[3:])
            elif c == 'f ':
                f.append([int(x.split('/')[0]) - 1 for x in line[2:].split()])
    V = np.loadtxt(v, dtype='f4'); TT = np.loadtxt(vt, dtype='f4'); NN = np.loadtxt(vn, dtype='f4')
    idx = []
    for fc in f:
        for i in range(1, len(fc) - 1):
            idx += [fc[0], fc[i], fc[i + 1]]
    data = np.hstack([V, NN, TT]).astype('f4')
    return data, np.array(idx, dtype='i4')

def prog(vs, fs):
    return ctx.program(vertex_shader=vs, fragment_shader=fs)

progs = {
    'buildings': prog(VS_SHIM + src('common_vert.glsl'), FS_SHIM + src('buildings_frag.glsl')),
    'ground': prog(VS_SHIM + src('common_vert.glsl'), FS_SHIM + src('ground_frag.glsl')),
    'roads': prog(VS_SHIM + src('common_vert.glsl'), FS_SHIM + src('roads_frag.glsl')),
    'traffic': prog(VS_SHIM + src('common_vert.glsl'), FS_SHIM + src('traffic_frag.glsl')),
    'paths': prog(VS_SHIM + src('common_vert.glsl'), FS_SHIM + src('paths_frag.glsl')),
    'lights': prog(VS_SHIM + src('lights_vert.glsl'), FS_SHIM + src('lights_frag.glsl')),
}
vaos = {}
for key in progs:
    data, idx = load_obj(key + '.obj')
    p = progs[key]
    vbo = ctx.buffer(data.tobytes()); ibo = ctx.buffer(idx.tobytes())
    attrs = [a for a in ('P', 'N', 'T') if a in p]
    fmt = ' '.join('3f' if a in attrs else '3x4' for a in ('P', 'N', 'T'))
    vaos[key] = ctx.vertex_array(p, [(vbo, fmt, *attrs)], ibo)

quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes())
bg_prog = prog(QUAD_VS, TOP_SHIM + src('bg_top.glsl').replace('out vec4 fragColor;', 'out vec4 fragColor;'))
post_prog = prog(QUAD_VS, TOP_SHIM + src('post_top.glsl'))
bg_vao = ctx.vertex_array(bg_prog, [(quad, '2f', 'pos')])
post_vao = ctx.vertex_array(post_prog, [(quad, '2f', 'pos')])
tilt_prog = prog(QUAD_VS, TOP_SHIM + src('tiltshift_top.glsl'))
tilt_vao = ctx.vertex_array(tilt_prog, [(quad, '2f', 'pos')])
fbo_tilt = ctx.framebuffer(color_attachments=[ctx.texture((W, H), 4, dtype='f2')])
for _p in (post_prog, tilt_prog, bg_prog):
    if 'uTDOutputInfo.res' in _p:
        _p['uTDOutputInfo.res'].value = (1.0 / W, 1.0 / H, float(W), float(H))

fbo_scene = ctx.framebuffer(color_attachments=[ctx.texture((W * SS, H * SS), 4, dtype='f2')], depth_attachment=ctx.depth_renderbuffer((W * SS, H * SS)))
fbo_bg = ctx.framebuffer(color_attachments=[ctx.texture((W, H), 4, dtype='f2')])
fbo_post = ctx.framebuffer(color_attachments=[ctx.texture((W, H), 4)])
tex_comp = ctx.texture((W, H), 4, dtype='f2'); tex_bloom = ctx.texture((W, H), 4, dtype='f2'); tex_hud = ctx.texture((W, H), 4)

routes = rs_core.load_routes(os.path.join(ROOT, 'data', 'routes.json'))
cityjs = json.load(open('/mnt/user-data/uploads/RED_SHOES_TD/data/citydata_sample.json', encoding='utf-8'))
show = rs_core.Show(routes, cityjs)
NP = show.n
tex_path = ctx.texture((NP, 2), 4, dtype='f4'); tex_path.filter = (moderngl.NEAREST, moderngl.NEAREST)
NT = max(1, len(routes['traffic_links']))
tex_traffic = ctx.texture((NT, 1), 4, dtype='f4'); tex_traffic.filter = (moderngl.NEAREST, moderngl.NEAREST)

FONTS = {w: os.path.join(ROOT, 'fonts', 'Pretendard-%s.otf' % w) for w in ('Regular', 'Medium', 'SemiBold', 'Bold')}
FONTS['CJK'] = '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'
_fc = {}
def font(w, s):
    k = (w, s)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONTS[w], s, index=1 if w == 'CJK' else 0)
    return _fc[k]

SCRIMS = {k: Image.open(os.path.join(ROOT, 'images', k + '.png')).convert('RGBA') for k in ('scrim_top', 'scrim_card', 'scrim_center')}
portraits = []
for i in range(3):
    pth = os.path.join(ROOT, 'images', 'persona_card_%d.png' % (i + 1))
    portraits.append(Image.open(pth).convert('RGBA') if os.path.exists(pth) else None)

def perspective(fovy, aspect, n, f):
    t = 1 / math.tan(math.radians(fovy) / 2)
    return np.array([[t / aspect, 0, 0, 0], [0, t, 0, 0], [0, 0, (f + n) / (n - f), 2 * f * n / (n - f)], [0, 0, -1, 0]], 'f4')

def lookat(eye, tgt, up):
    eye, tgt, up = map(np.array, (eye, tgt, up))
    f = tgt - eye; f /= np.linalg.norm(f)
    s = np.cross(f, up); s /= np.linalg.norm(s)
    u = np.cross(s, f)
    m = np.eye(4, dtype='f4')
    m[0, :3] = s; m[1, :3] = u; m[2, :3] = -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m

def set_u(p, name, val):
    if name in p:
        p[name].value = tuple(val) if hasattr(val, '__len__') else val

def draw_hud(fr):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    hud = fr['hud']
    for sk in ('scrim_top', 'scrim_card', 'scrim_center'):
        if sk in hud and hud[sk]['a'] > 0.01:
            a = np.array(SCRIMS[sk]).astype('f4'); a[..., 3] *= hud[sk]['a']
            im.alpha_composite(Image.fromarray(a.astype('u1')))
    if 'p_img' in hud and portraits[hud['p_img']['index']] is not None and hud['p_img']['a'] > 0.01:
        a = np.array(portraits[hud['p_img']['index']]).astype('f4'); a[..., 3] *= hud['p_img']['a']
        im.alpha_composite(Image.fromarray(a.astype('u1')))
    for k in rs_hud.ORDER:
        if k not in hud:
            continue
        e = hud[k]
        if not e.get('text') or e['a'] <= 0.01:
            continue
        x, y, size, wgt, al, col = rs_hud.LAYOUT[k]
        f = font(wgt, size)
        anchor = {'left': 'lm', 'center': 'mm', 'right': 'rm'}[al]
        c = tuple(int(255 * v) for v in col) + (int(255 * min(1, e['a'])),)
        if k in ('alert', 'noreroute', 'line1', 'line2', 'title'):
            sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(sh).text((x, y + 2), e['text'], font=f, fill=(0, 0, 0, int(160 * e['a'])), anchor=anchor)
            sh = Image.fromarray(cv2.GaussianBlur(np.array(sh), (0, 0), 6))
            im.alpha_composite(sh)
        dr.text((x, y), e['text'], font=f, fill=c, anchor=anchor)
    a = np.array(im).astype('f4') / 255
    a[..., :3] *= a[..., 3:4]
    return (a * 255).astype('u1')

def render(fr):
    eye, tgt, fwd = fr['eye'], fr['target'], fr['fwd']
    up = fwd
    view = lookat(eye, tgt, up)
    proj = perspective(fr['cam']['fov'], W / H, 0.05, 200.0)
    mvp = (proj @ view).T.copy()
    caminv = np.linalg.inv(view).T.copy()
    r0, r1 = fr['paths']
    tex_path.write(np.array([r0, r1], 'f4').tobytes())
    tt = show.traffic_table()
    tex_traffic.write(np.array([[list(t) + [0.0] for t in tt]], 'f4').tobytes())
    bg = fr['bg']

    fbo_scene.use(); ctx.viewport = (0, 0, W * SS, H * SS)
    ctx.clear(0, 0, 0, 0, depth=1.0)
    for key, p in progs.items():
        set_u(p, 'uMVP', mvp.flatten()); set_u(p, 'uCamInv', caminv.flatten())
        set_u(p, 'uLook', fr['uLook']); set_u(p, 'uFog', fr['uFog']); set_u(p, 'uBg', list(bg) + [1.0])
        set_u(p, 'uPath', fr['uPath']); set_u(p, 'uTraffic', fr['uTraffic']); set_u(p, 'uLight', fr['uLight'])
    ctx.enable(moderngl.DEPTH_TEST); ctx.disable(moderngl.BLEND)
    ctx.enable(moderngl.BLEND); ctx.blend_func = (moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA)
    for key in ('ground', 'roads', 'buildings'):
        vaos[key].render()
    ctx.blend_func = (moderngl.ONE, moderngl.ONE)
    ctx.depth_mask = False
    tex_traffic.use(0); set_u(progs['traffic'], 'sTraffic', 0)
    vaos['traffic'].render()
    vaos['lights'].render()
    ctx.disable(moderngl.DEPTH_TEST)
    tex_path.use(0); set_u(progs['paths'], 'sPathData', 0)
    vaos['paths'].render()
    ctx.depth_mask = True
    ctx.disable(moderngl.BLEND)

    scene = np.frombuffer(fbo_scene.color_attachments[0].read(), 'f2').reshape(H * SS, W * SS, 4).astype('f4')
    scene = cv2.resize(scene, (W, H), interpolation=cv2.INTER_AREA)
    # 배경
    fbo_bg.use(); ctx.viewport = (0, 0, W, H)
    set_u(bg_prog, 'uBgCol', list(bg) + [1]); set_u(bg_prog, 'uGrade', fr['uGrade'])
    bg_vao.render(moderngl.TRIANGLE_STRIP)
    bgimg = np.frombuffer(fbo_bg.color_attachments[0].read(), 'f2').reshape(H, W, 4).astype('f4')
    comp = scene[..., :3] + bgimg[..., :3] * (1 - np.clip(scene[..., 3:4], 0, 1))
    # 블룸
    small = cv2.resize(comp, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    lum = small.max(axis=2, keepdims=True)
    bright = small * np.clip((lum - 0.55) / 0.6, 0, 1)
    bl = sum(cv2.GaussianBlur(bright, (0, 0), s) * w for s, w in ((2, 0.35), (6, 0.35), (16, 0.3)))
    bl = cv2.resize(bl, (W, H), interpolation=cv2.INTER_LINEAR)
    tex_comp.write(np.dstack([comp, np.ones((H, W, 1))]).astype('f2').tobytes())
    tex_bloom.write(np.dstack([bl, np.ones((H, W, 1))]).astype('f2').tobytes())
    tex_hud.write(np.flipud(draw_hud(fr)).tobytes())
    # 틸트시프트
    fbo_tilt.use(); ctx.viewport = (0, 0, W, H)
    tex_comp.use(0)
    if 'sTD2DInputs' in tilt_prog:
        u = tilt_prog['sTD2DInputs']
        u.value = (0,) * u.array_length if u.array_length > 1 else 0
    set_u(tilt_prog, 'uTilt', fr.get('uTilt', (0.45, 0.12, 10, 0.8)))
    tilt_vao.render(moderngl.TRIANGLE_STRIP)
    fbo_post.use()
    fbo_tilt.color_attachments[0].use(0); tex_bloom.use(1); tex_hud.use(2)
    if 'sTD2DInputs' in post_prog:
        u = post_prog['sTD2DInputs']
        u.value = (0, 1, 2)[:u.array_length] if u.array_length > 1 else 0
    set_u(post_prog, 'uGrade', fr['uGrade']); set_u(post_prog, 'uFade', fr['uFade'])
    post_vao.render(moderngl.TRIANGLE_STRIP)
    img = np.frombuffer(fbo_post.read(components=3), 'u1').reshape(H, W, 3)
    return np.flipud(img)

def scenario():
    """자동 시나리오: 대기 → 발 감지 → 1막 이탈 3회 → 2막 → 3막"""
    t = 0.0
    dt = 1 / 30
    events = []
    while True:
        st = show.state
        foot = None
        keys = []
        if st == 'IDLE':
            foot = 'S' if t > 2.0 else None
            if t > 14 and show.time > 14:
                pass
        elif st == 'ACT1':
            s = show.st
            foot = 'S'
            if 6.0 < s < 7.0: foot = 'L'
            if 11.0 < s < 12.0: foot = 'R'
            if 16.0 < s < 17.0: foot = 'L'
        else:
            foot = 'S'
        fr = show.update(dt, foot, keys)
        yield t, fr
        t += dt
        if st == 'ACT3' and show.state == 'IDLE':
            break
        if t > 200:
            break

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'frames'
    if mode == 'frames':
        want = {('IDLE', 1.5): 'idle', ('ACT1', 4.0): 'act1_nav', ('ACT1', 7.2): 'act1_alert', ('ACT1', 17.6): 'act1_noreroute',
                ('ACT2', 9.0): 'act2_p1', ('ACT2', 30.0): 'act2_p2', ('ACT2', 52.0): 'act2_p3', ('ACT3', 8.0): 'act3_rise', ('ACT3', 20.0): 'act3_line'}
        done = set()
        for t, fr in scenario():
            for (st, tt), name in want.items():
                if name in done:
                    continue
                if fr['state'] == st and fr['st'] >= tt:
                    Image.fromarray(render(fr)).save(os.path.join(OUT, name + '.png'))
                    done.add(name)
                    print('frame', name, flush=True)
            if len(done) == len(want):
                break
    else:
        step = int(sys.argv[3]) if len(sys.argv) > 3 else 1
        p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(30 // step),
                              '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', os.path.join(OUT, 'preview.mp4')], stdin=subprocess.PIPE)
        n = 0
        cues = []
        for t, fr in scenario():
            if n % step == 0:
                p.stdin.write(render(fr).tobytes())
            for c in fr['cues']:
                cues.append((t, c))
            n += 1
        p.stdin.close(); p.wait()
        print('video frames', n, flush=True)
        # 사운드트랙: 쇼가 낸 사운드 신호(cue) 그대로 믹스
        import wave
        SR = 48000
        total = int((n / 30.0 + 1) * SR)
        mix = np.zeros((total, 2), 'f4')
        def load(name):
            with wave.open(os.path.join(ROOT, 'audio', name + '.wav')) as w:
                a = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype('f4') / 32768
                a = a.reshape(-1, w.getnchannels())
                if a.shape[1] == 1: a = np.repeat(a, 2, 1)
                if w.getframerate() != SR:
                    idx = np.linspace(0, len(a) - 1, int(len(a) * SR / w.getframerate())).astype(int); a = a[idx]
                return a
        bgm_t = [(0.0, 'bgm_idle')] + [(t, c) for t, c in cues if c.startswith('bgm')]
        for i, (t0, name) in enumerate(bgm_t):
            t1 = bgm_t[i + 1][0] if i + 1 < len(bgm_t) else n / 30.0
            a = load(name); seg = int((t1 - t0 + 2.0) * SR)
            reps = np.tile(a, (seg // len(a) + 1, 1))[:seg]
            env = np.ones(seg); f = int(1.5 * SR); env[:f] = np.linspace(0, 1, f); env[-f:] = np.linspace(1, 0, f)
            i0 = int(t0 * SR); i1 = min(total, i0 + seg)
            mix[i0:i1] += reps[:i1 - i0] * env[:i1 - i0, None] * 0.55
        for t, c in cues:
            if c.startswith('bgm'): continue
            try: a = load(c)
            except Exception: continue
            i0 = int(t * SR); i1 = min(total, i0 + len(a))
            mix[i0:i1] += a[:i1 - i0] * (0.9 if c.startswith('v_') else 0.5)
        mix /= max(1.0, np.abs(mix).max() / 0.9)
        wp = os.path.join(OUT, 'preview_audio.wav')
        with wave.open(wp, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(OUT, 'preview.mp4'), '-i', wp, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', os.path.join(OUT, 'RED_SHOES_preview.mp4')])
        print('muxed', flush=True)
