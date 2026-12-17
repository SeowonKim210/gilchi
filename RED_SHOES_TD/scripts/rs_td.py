"""
RED SHOES · TouchDesigner 런타임 (Text DAT 'ctrl'이 이 파일을 불러옵니다)

매 프레임 ctrl_exec(Execute DAT) → tick()
  입력: 웹캠 발 위치(foot_chop) / 키보드(keys) / 서울 실시간 도시데이터(백그라운드 스레드)
  처리: rs_core.Show (상태 머신·카메라·연출)
  출력: 카메라, GLSL 유니폼, 경로·교통 데이터 텍스처, HUD, 아두이노 시리얼, 사운드

키보드 (TouchDesigner 창이 선택돼 있을 때)
  Space  관객 있음/없음 토글 (웹캠 없이 시연)      A / D  왼발 / 오른발 이탈 (누르는 동안)
  N      다음 막으로        I  대기 화면으로        B  웹캠 빈 바닥 다시 찍기
  W      출력 창 열기 (두 번째 모니터 전체화면)    G  디버그 표시 토글
"""
import os, sys, json, math, time, threading, urllib.request, urllib.parse

BASE = parent()            # /project1/RED_SHOES
ROOT = BASE.par.Root.eval().replace('\\', '/').rstrip('/')
# 쇼 로직과 HUD 배치는 같은 네트워크 안의 Text DAT(rs_core, rs_hud)에 들어 있습니다
rs_core = op('rs_core').module
rs_hud = op('rs_hud').module

import builtins
# 실행 중 상태는 파이썬 메모리에만 (.toe 저장 시 피클 오류 방지)
S = builtins.__dict__.setdefault('_RED_SHOES_STATE', {})


def _np():
    import numpy
    return numpy


# ------------------------------------------------------------------ 초기화
def init(force=False):
    if S.get('show') is not None and not force:
        return
    routes = json.loads(op('routes_json').text)          # 경로 데이터는 Text DAT에 내장
    city = None
    try:
        with open(ROOT + '/data/citydata_live.json', encoding='utf-8') as f:
            city = json.load(f)                          # 마지막으로 받은 실시간 데이터
    except Exception:
        try:
            city = json.loads(op('citydata_cache').text)  # 없으면 내장된 데이터
        except Exception:
            city = None
    S['show'] = rs_core.Show(routes, city)
    S['last_t'] = time.perf_counter()
    S['keys_prev'] = {}
    S['sim_present'] = False
    S['debug'] = False
    S['hud_cache'] = {}
    S['traffic_dirty'] = True
    S['fetch_next'] = 0.0
    S['fetching'] = False
    S['new_city'] = None
    S['bg_capture_frames'] = 0
    S['foot_hist'] = []
    S['last_foot'] = None
    S['data_status'] = 'cache'
    _upload_traffic()


# ------------------------------------------------------------------ 도시데이터 (스레드)
def _fetch_worker(key, area, root, box):
    """백그라운드 스레드: 모듈 전역을 쓰지 않고 box(dict)에만 결과를 넣습니다"""
    import json as _json, urllib.request as _ur, urllib.parse as _up
    try:
        url = 'http://openapi.seoul.go.kr:8088/%s/json/citydata/1/5/%s' % (key, _up.quote(area))
        with _ur.urlopen(url, timeout=20) as r:
            raw = r.read()
        js = _json.loads(raw)
        if 'CITYDATA' in js:
            with open(root + '/data/citydata_live.json', 'wb') as f:
                f.write(raw)
            box['new_city'] = js
        else:
            box['fetch_error'] = str(js)[:200]
    except Exception as ex:
        box['fetch_error'] = repr(ex)
    box['fetching'] = False


def _maybe_fetch(now):
    if not BASE.par.Livedata.eval() or S.get('fetching'):
        return
    if now < S.get('fetch_next', 0):
        return
    S['fetching'] = True
    S['fetch_next'] = now + max(60.0, float(BASE.par.Datainterval.eval()))
    key = BASE.par.Apikey.eval().strip() or 'sample'
    threading.Thread(target=_fetch_worker, args=(key, '광화문·덕수궁', ROOT, S), daemon=True).start()


# ------------------------------------------------------------------ 입력
KEYS = ['a', 's', 'd', 'space', 'n', 'i', 'b', 'w', 'g']


def _keys():
    k = op('keys')
    cur = {}
    if k is not None and k.numChans:
        for i, name in enumerate(KEYS):
            if i < k.numChans:
                cur[name] = k[i].eval() > 0.5
    prev = S.get('keys_prev', {})
    pressed = [n for n, v in cur.items() if v and not prev.get(n)]
    S['keys_prev'] = cur
    return cur, pressed


def _foot_from_camera():
    """웹캠 3분할 (왼쪽·가운데·오른쪽) 배경 차이 → 'L'/'S'/'R'/None"""
    if not BASE.par.Webcam.eval():
        return None, (0, 0, 0)
    c = op('foot_chop')
    try:
        ch = c['r']
        v = [ch[i] for i in range(3)]
    except Exception:
        return None, (0, 0, 0)
    if BASE.par.Mirror.eval():
        v = v[::-1]
    th = float(BASE.par.Footthresh.eval())
    l, m, r = v
    if max(v) < th:
        foot = None
    elif l > th and l > m * 0.85 and l > r:
        foot = 'L'
    elif r > th and r > m * 0.85 and r > l:
        foot = 'R'
    else:
        foot = 'S'
    # 짧은 흔들림 제거 (최근 6프레임 다수결)
    h = S['foot_hist']
    h.append(foot)
    if len(h) > 6:
        h.pop(0)
    best = max(set(h), key=h.count)
    return best, tuple(v)


# ------------------------------------------------------------------ 출력 도우미
def _setvec(o, i, vals):
    p = o.par
    v = list(vals) + [0, 0, 0, 0]
    getattr(p, 'vec%dvaluex' % i).val = v[0]
    getattr(p, 'vec%dvaluey' % i).val = v[1]
    getattr(p, 'vec%dvaluez' % i).val = v[2]
    getattr(p, 'vec%dvaluew' % i).val = v[3]


def _camera(fr):
    np = _np()
    eye = np.array(fr['eye']); tgt = np.array(fr['target']); up = np.array(fr['fwd'])
    f = tgt - eye; f /= np.linalg.norm(f)
    s = np.cross(f, up); s /= np.linalg.norm(s)
    u = np.cross(s, f)
    R = np.stack([s, u, -f], axis=1)          # 열 = 카메라 로컬 X, Y, Z
    b = math.asin(max(-1.0, min(1.0, -R[2, 0])))
    a = math.atan2(R[2, 1], R[2, 2])
    c = math.atan2(R[1, 0], R[0, 0])
    cam = op('cam')
    cam.par.tx, cam.par.ty, cam.par.tz = float(eye[0]), float(eye[1]), float(eye[2])
    cam.par.rx, cam.par.ry, cam.par.rz = math.degrees(a), math.degrees(b), math.degrees(c)
    vf = math.radians(fr['cam']['fov'])
    cam.par.fov = math.degrees(2 * math.atan(math.tan(vf / 2) * 1280 / 720))


def _upload_paths(fr):
    np = _np()
    r0, r1 = fr['paths']
    arr = np.zeros((2, len(r0), 4), dtype=np.float32)
    arr[0] = np.array(r0, dtype=np.float32)
    arr[1] = np.array(r1, dtype=np.float32)
    BASE.store('rs_pathdata', arr)
    op('path_data').cook(force=True)


def _upload_traffic():
    np = _np()
    tab = S['show'].traffic_table()
    arr = np.zeros((1, max(1, len(tab)), 4), dtype=np.float32)
    for i, t in enumerate(tab):
        arr[0, i, :3] = t
    BASE.store('rs_trafficdata', arr)
    try:
        op('traffic_data').cook(force=True)
    except Exception:
        pass


def _hud(fr):
    hud = fr['hud']
    cache = S['hud_cache']
    for k in rs_hud.ORDER:
        t = op('hud_' + k)
        if t is None:
            continue
        e = hud.get(k)
        a = e['a'] if e and e.get('text') else 0.0
        txt = e['text'] if e else ''
        if txt and cache.get(k) != txt:
            t.par.text = txt
            cache[k] = txt
        t.par.fontalpha = max(0.0, min(1.0, a))
        t.bypass = a <= 0.003
    for k in ('scrim_top', 'scrim_card', 'scrim_center'):
        o = op('lv_' + k)
        if o is not None:
            o.par.opacity = hud.get(k, {}).get('a', 0.0)
    pi = hud.get('p_img')
    for i in range(3):
        o = op('lv_persona_%d' % (i + 1))
        if o is not None:
            o.par.opacity = pi['a'] if (pi and pi['index'] == i) else 0.0
    sh = op('lv_shoe')
    if sh is not None:
        sh.par.opacity = hud.get('shoe', {}).get('a', 0.0) * 0.0
    cd = op('lv_camdebug')
    if cd is not None:
        cd.par.opacity = 0.55 if S['debug'] else 0.0
    dbg = op('hud_debug')
    if dbg is not None:
        if S['debug']:
            show = S['show']
            dbg.par.text = 'STATE %s  %.1fs  | foot %s  zones %s  | dev %d | data %s | serial %s' % (
                show.state, show.st, S.get('last_foot'), ' '.join('%.2f' % z for z in S.get('zones', (0, 0, 0))),
                show.dev_count, S.get('data_status'), 'ON' if BASE.par.Serialactive.eval() else 'off')
        dbg.par.fontalpha = 1.0 if S['debug'] else 0.0


def _serial(cmds):
    if not cmds:
        return
    s = op('serial')
    if s is None or not BASE.par.Serialactive.eval():
        return
    for c in cmds:
        try:
            s.send(c, terminator='\n')
        except Exception:
            pass


BGM = {'bgm_idle': 'bgm_idle', 'bgm_act1': 'bgm_act1', 'bgm_act2': 'bgm_act2', 'bgm_act3': 'bgm_act3'}


def _audio(cues, dt):
    for c in cues:
        if c in BGM:
            S['bgm'] = BGM[c]
            o = op('a_' + c)
            if o is not None:
                o.par.cuepulse.pulse()
        else:
            o = op('a_' + c)
            if o is not None:
                o.par.cuepulse.pulse()
                o.par.play = True
    cur = S.get('bgm', 'bgm_idle')
    master = float(BASE.par.Volume.eval())
    vols = S.setdefault('bgm_vol', {})
    for name in BGM:
        o = op('a_' + name)
        if o is None:
            continue
        v = vols.get(name, 0.0)
        v += ((1.0 if name == cur else 0.0) - v) * min(1.0, dt * 0.7)
        vols[name] = v
        o.par.volume = v * master * 0.8


# ------------------------------------------------------------------ 메인 루프
def tick():
    if S.get('show') is None:
        init()
    show = S['show']
    now = time.perf_counter()
    dt = now - S['last_t']
    S['last_t'] = now

    # 도시데이터
    _maybe_fetch(now)
    if S.get('new_city') is not None:
        show.set_citydata(S['new_city'])
        S['new_city'] = None
        S['traffic_dirty'] = True
        S['data_status'] = 'live ' + time.strftime('%H:%M')
    if S['traffic_dirty']:
        _upload_traffic()
        S['traffic_dirty'] = False

    # 아두이노 업로드 도구(tools/arduino_upload.py)가 보낸 연결 요청
    box = __import__('builtins').__dict__.get('_RED_SHOES_ARDUINO')
    if box:
        if box.pop('disconnect', False):
            BASE.par.Serialactive = False
        port = box.pop('connect', None)
        if port:
            BASE.par.Serialport = port
            BASE.par.Serialactive = True

    # 입력
    cur, pressed = _keys()
    keys = []
    if 'space' in pressed:
        S['sim_present'] = not S['sim_present']
    if 'n' in pressed:
        keys.append('next')
    if 'i' in pressed:
        keys.append('idle')
        S['sim_present'] = False
    if 'b' in pressed:
        capture_background()
    if 'w' in pressed:
        op('window').par.winopen.pulse()
    if 'g' in pressed:
        S['debug'] = not S['debug']
    foot, zones = _foot_from_camera()
    S['zones'] = zones
    if S['sim_present'] and foot is None:
        foot = 'S'
    if cur.get('a'):
        foot = 'L'
    elif cur.get('d'):
        foot = 'R'
    S['last_foot'] = foot

    fr = show.update(dt, foot, keys)

    # 출력
    _camera(fr)
    for name, blocks in (('mat_buildings', ('uLook', 'uFog', 'uBg')), ('mat_ground', ('uLook', 'uFog', 'uBg')),
                         ('mat_roads', ('uLook', 'uFog', 'uBg'))):
        m = op(name)
        _setvec(m, 0, fr['uLook']); _setvec(m, 1, fr['uFog']); _setvec(m, 2, list(fr['bg']) + [1.0])
    _setvec(op('mat_paths'), 0, fr['uPath'])
    _setvec(op('mat_traffic'), 0, fr['uTraffic'])
    _setvec(op('mat_lights'), 0, fr['uLight'])
    m = op('mat_pc')                                     # 포인트 클라우드 (라이다 스캔)
    if m is not None and 'uPC' in fr:
        _setvec(m, 0, fr['uPC']); _setvec(m, 1, fr['uScan']); _setvec(m, 2, fr['uFog']); _setvec(m, 3, fr['uLook'])
        if 'uFlow' in fr:
            _setvec(m, 5, fr['uFlow'])
    f = op('path_feedback')                              # 이동 동선 잔상
    if f is not None and 'uFeedback' in fr:
        _setvec(f, 0, fr['uFeedback']); _setvec(f, 1, fr['uFbTint'])
    _setvec(op('bg'), 0, list(fr['bg']) + [1.0]); _setvec(op('bg'), 1, fr['uGrade'])
    _setvec(op('post'), 0, fr['uGrade']); _setvec(op('post'), 1, fr['uFade'])
    _setvec(op('tiltshift'), 0, fr['uTilt'])
    _upload_paths(fr)
    _hud(fr)
    _serial(fr['cmds'])
    _audio(fr['cues'], dt)
    if S.get('bg_capture_frames', 0) > 0:
        S['bg_capture_frames'] -= 1
        if S['bg_capture_frames'] == 0:
            op('bg_cache').par.active = False


def capture_background():
    """발판이 비어 있을 때 호출 — 지금 웹캠 화면을 '빈 바닥'으로 저장"""
    c = op('bg_cache')
    if c is None:
        return
    c.par.active = True
    S['bg_capture_frames'] = 3


def reset():
    init(force=True)
