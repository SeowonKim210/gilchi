"""
RED SHOES · 쇼 컨트롤러 (TouchDesigner 의존성 없는 순수 파이썬)

TouchDesigner(rs_td.py)와 미리보기 렌더러가 같은 코드를 씁니다.
매 프레임 Show.update(dt, foot, keys) → 카메라·셰이더 값·HUD·시리얼·사운드 명령을 계산합니다.

상태:  IDLE → ACT1(최적의 세계) → ACT2(각자의 길) → ACT3(줌아웃) → IDLE
발 입력: 'L' 왼쪽 / 'S' 가운데 / 'R' 오른쪽 / None 없음
"""
import json, math

# ---------------------------------------------------------------- 연출 상수
T_PRESENCE = 2.0        # 발 감지 후 시작까지
T_ABSENT = 3.0          # 발이 사라지면 대기로
ACT1_DRIVE = 30.0       # 1막 내비 주행 시간
ACT1_NEED = 3           # 이탈 횟수
DEV_COOLDOWN = 1.6
NOREROUTE_HOLD = 3.6
P_INTRO = 2.6           # 페르소나 카드 등장
P_WALK = 17.0           # 페르소나 길 그리기
P_OUTRO = 1.4
ACT3_LEN = 44.0
FADE_IDLE = 2.5

C_NAV = (1.0, 0.80, 0.34)   # 길은 모두 노란색
C_RED = (1.0, 0.70, 0.30)
C_GOLD = (1.0, 0.80, 0.34)
C_P = [(1.0, 0.80, 0.34), (1.0, 0.84, 0.42), (1.0, 0.76, 0.30)]   # 세 사람의 길도 모두 노란색 (농도만 아주 조금 다름)
MINIMAL_TEXT = True   # 미디어아트: 글은 타이틀·안내 한 줄·마지막 문장·출처만

PERSONAS = [
    {
        'no': '01', 'name': '처음 가는 회사에 면접 가는 취준생',
        'crit': '기준 · 늦을까 봐 불안한 마음',
        'quote': '“처음 걷는 길은 꼭 한 번은 틀린다.”',
        'data_key': 'crowd', 'vib': '1',
        'variants': {'calm': 'p1_calm', 'crowd': 'p1_crowd'},
    },
    {
        'no': '02', 'name': '땡땡이치고 산책하는 대학생',
        'crit': '기준 · 오늘의 날씨와 기분',
        'quote': '“선선하니까, 조금 더 걸어도 돼.”',
        'data_key': 'weather', 'vib': '2',
        'variants': {'long': 'p2_long', 'short': 'p2_short'},
    },
    {
        'no': '03', 'name': '퇴근길 한 정거장 먼저 내린 신입사원',
        'crit': '기준 · 아무와도 마주치지 않기',
        'quote': '“돌아가도 괜찮아. 오늘은 혼자 걷고 싶어.”',
        'data_key': 'traffic', 'vib': '3',
        'variants': {'mild': 'p3_mild', 'strong': 'p3_strong'},
    },
]

LINE1 = '세상에 망한 길은 없다.'
LINE2 = '최적이라는 기준이 있었을 뿐이다.'


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


def ang_lerp(a, b, t):
    d = (b - a + math.pi) % (2 * math.pi) - math.pi
    return a + d * t


def fmt_int(v):
    try:
        return '{:,}'.format(int(float(v)))
    except Exception:
        return str(v)


# ---------------------------------------------------------------- 도시데이터 해석
def parse_citydata(js):
    """서울 실시간 도시데이터 JSON → 작품에서 쓰는 값"""
    out = {'ok': False}
    try:
        c = js['CITYDATA']
    except Exception:
        return out
    try:
        p = c['LIVE_PPLTN_STTS'][0]
        out['congest'] = p.get('AREA_CONGEST_LVL', '')
        out['ppl_min'] = p.get('AREA_PPLTN_MIN', '')
        out['ppl_max'] = p.get('AREA_PPLTN_MAX', '')
        out['ppl_time'] = p.get('PPLTN_TIME', '')
    except Exception:
        pass
    try:
        w = c['WEATHER_STTS'][0]
        out['temp'] = float(w.get('TEMP', 'nan'))
        out['humid'] = float(w.get('HUMIDITY', 'nan'))
        out['pcp_type'] = w.get('PRECPT_TYPE', '')
        out['pm10'] = w.get('PM10_INDEX', '')
        out['w_time'] = w.get('WEATHER_TIME', '')
    except Exception:
        pass
    try:
        rd = c['ROAD_TRAFFIC_STTS']
        out['road_idx'] = rd['AVG_ROAD_DATA'].get('ROAD_TRAFFIC_IDX', '')
        out['road_spd'] = rd['AVG_ROAD_DATA'].get('ROAD_TRAFFIC_SPD', '')
        links = {}
        jam = 0
        for r in rd['ROAD_TRAFFIC_STTS']:
            v = {'원활': 0.0, '서행': 0.5, '정체': 1.0}.get(r.get('IDX'), -1)
            try:
                spd = float(r.get('SPD', 0))
            except Exception:
                spd = 0.0
            links[r['LINK_ID']] = (v, spd)
            jam += v >= 1.0
        out['links'] = links
        out['jam_ratio'] = jam / max(1, len(links))
    except Exception:
        out['links'] = {}
        out['jam_ratio'] = 0.0
    try:
        out['events'] = [e.get('EVENT_NM', '') for e in c.get('EVENT_STTS', [])][:5]
    except Exception:
        out['events'] = []
    out['ok'] = True
    return out


def choose_variant(pi, d):
    """페르소나별 실시간 데이터 규칙"""
    if pi == 0:
        crowd = d.get('congest', '') in ('약간 붐빔', '붐빔')
        key = 'crowd' if crowd else 'calm'
        line = '실시간 인구 혼잡도 · %s  %s–%s명' % (d.get('congest', '—'), fmt_int(d.get('ppl_min', 0)), fmt_int(d.get('ppl_max', 0)))
        rule = '붐비면 광장을 피해 골목으로' if crowd else '여유로우니 광장을 가로질러'
    elif pi == 1:
        t = d.get('temp', 15.0); h = d.get('humid', 50.0)
        rain = d.get('pcp_type', '없음') not in ('', '없음', None)
        nice = (not rain) and (7.0 <= t <= 27.0) and (h < 88)
        key = 'long' if nice else 'short'
        line = '기온 %.1f℃ · 습도 %d%% · %s' % (t, int(h), '비·눈' if rain else '강수 없음')
        rule = '선선하니 청계천·돌담길로 길게' if nice else '궂은 날씨, 짧게 돌아서'
    else:
        jr = d.get('jam_ratio', 0.0)
        strong = jr > 0.18
        key = 'strong' if strong else 'mild'
        line = '도로 소통 · %s  정체 구간 %d%%' % (d.get('road_idx', '—'), round(jr * 100))
        rule = '정체 구간까지 크게 우회' if strong else '대로만 살짝 피해서'
    return key, line, rule


# ---------------------------------------------------------------- 경로 유틸
class Path:
    def __init__(self, m):
        self.m = m
        self.id = m['id']
        self.key = m['key']
        self.len_m = m['len_m']
        self.pts = m['samples']
        self.turns = m.get('turns', [])
        acc = [0.0]
        for a, b in zip(self.pts[:-1], self.pts[1:]):
            acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.acc = acc
        self.total = max(acc[-1], 1e-6)

    def at(self, t):
        """진행비 t → (x, y, 진행 방향 yaw)"""
        s = clamp(t) * self.total
        acc = self.acc
        lo, hi = 0, len(acc) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if acc[mid] <= s:
                lo = mid
            else:
                hi = mid
        a, b = self.pts[lo], self.pts[hi]
        seg = max(acc[hi] - acc[lo], 1e-9)
        f = (s - acc[lo]) / seg
        x = a[0] + (b[0] - a[0]) * f
        y = a[1] + (b[1] - a[1]) * f
        # 앞쪽 몇 점으로 방향(부드럽게)
        j = min(len(self.pts) - 1, hi + 6)
        i = max(0, lo - 2)
        dx = self.pts[j][0] - self.pts[i][0]
        dy = self.pts[j][1] - self.pts[i][1]
        yaw = math.atan2(dx, dy)
        return x, y, yaw


# ---------------------------------------------------------------- 쇼
class Show:
    def __init__(self, routes, citydata=None):
        self.routes = routes
        self.paths = [Path(m) for m in routes['paths']]
        self.by_key = {p.key: p for p in self.paths}
        self.n = len(self.paths)
        self.branches = [p for p in self.paths if p.m['kind'] == 'branch']
        self.link_index = {l['id']: i for i, l in enumerate(routes['traffic_links'])}
        self.data = parse_citydata(citydata) if citydata else {'ok': False, 'links': {}, 'jam_ratio': 0}
        bx = [p.m['bbox'] for p in self.paths if p.m['kind'] != 'branch']
        self.center = ((min(b[0] for b in bx) + max(b[2] for b in bx)) / 2, (min(b[1] for b in bx) + max(b[3] for b in bx)) / 2)
        self.time = 0.0
        self.cam = {'x': self.center[0], 'y': self.center[1], 'yaw': 0.0, 'pitch': 0.62, 'dist': 16.0, 'fov': 38.0}
        self.reset_idle()

    # ------------------------------------------------ 외부 입력
    def set_citydata(self, js):
        d = parse_citydata(js)
        if d.get('ok'):
            self.data = d

    def traffic_table(self):
        """링크 인덱스 순서의 (혼잡 0..1, 속도/60, 유효) 목록"""
        tab = []
        links = self.data.get('links', {})
        for l in self.routes['traffic_links']:
            v = links.get(l['id'])
            if v and v[0] >= 0:
                tab.append((v[0], clamp(v[1] / 60.0, 0.02, 1.0), 1.0))
            else:
                tab.append((0.0, 0.0, 0.0))
        return tab

    # ------------------------------------------------ 상태 전환
    def reset_idle(self):
        self.state = 'IDLE'
        self.st = 0.0
        self.trans = getattr(self, 'trans', 0.0)
        self.present_t = 0.0
        self.absent_t = 0.0
        self.dev_count = 0
        self.dev_cool = 0.0
        self.alert = 0.0
        self.alert_side = None
        self.revealed = {}            # 경로 ID → [진행, 밝기, 모드, 머리]
        self.nav_t = 0.0
        self.persona_i = -1
        self.persona_keys = []
        self.persona_lines = []
        self.turn_fired = set()
        self.last_foot = None
        self.fade = 1.0
        self.noreroute_t = -1.0
        self.arrived = False
        self.cmds = []
        self.cues = []
        self.idle_fade_out = -1.0
        self.led = 0
        self.vib_mode = 'S'

    def goto(self, state):
        self.state = state
        self.st = 0.0
        self.trans = 1.0          # 막 전환 디졸브 (1 → 0)
        if state == 'ACT1':
            self.revealed = {self.by_key['act1'].id: [0.0, 1.0, 0.0, 1.0]}
            self.nav_t = 0.0
            self.dev_count = 0
            self.noreroute_t = -1.0
            self.arrived = False
            self.cues += ['bgm_act1', 'v_start']
            self.cmds += ['S', 'a']
        elif state == 'ACT2':
            self.persona_keys = []
            self.persona_lines = []
            for i in range(3):
                k, line, rule = choose_variant(i, self.data)
                self.persona_keys.append(PERSONAS[i]['variants'][k])
                self.persona_lines.append((line, rule))
            self.persona_i = -1
            self.turn_fired = set()
            # 1막 이탈 갈래는 '인정된 길'로
            for pid, v in self.revealed.items():
                if self.paths[pid].m['kind'] == 'branch':
                    v[2] = 3.0
            self.cues += ['bgm_act2', 'chime']
        elif state == 'ACT3':
            self.cues += ['bgm_act3']
            self.cmds += ['4']
        elif state == 'IDLE':
            self.reset_idle()
            self.cues += ['bgm_idle']
            self.cmds += ['S', 'a']

    # ------------------------------------------------ 프레임
    def update(self, dt, foot=None, keys=()):
        """dt 초, foot ∈ {'L','S','R',None}, keys: 'start','next','idle','L','R','S' 등"""
        self.cmds = []
        self.cues = []
        dt = clamp(dt, 0.0, 0.1)
        self.time += dt
        self.st += dt
        for k in keys:
            if k in ('L', 'R', 'S'):
                foot = k
        present = foot is not None
        if present:
            self.present_t += dt
            self.absent_t = 0.0
        else:
            self.absent_t += dt
            self.present_t = 0.0

        if 'idle' in keys and self.state != 'IDLE':
            self.goto('IDLE')
        if 'next' in keys:
            nxt = {'IDLE': 'ACT1', 'ACT1': 'ACT2', 'ACT2': 'ACT3', 'ACT3': 'IDLE'}[self.state]
            self.goto(nxt)

        s = self.state
        if s == 'IDLE':
            self._idle(dt, present, keys)
        elif s == 'ACT1':
            self._act1(dt, foot)
        elif s == 'ACT2':
            self._act2(dt)
        elif s == 'ACT3':
            self._act3(dt)
        # 관객이 떠나면 대기 (3막 마지막 장면은 끝까지 보여줌)
        if s in ('ACT1', 'ACT2') and self.absent_t > T_ABSENT and self.state == s:
            self.goto('IDLE')
        self.alert = max(0.0, self.alert - dt * 0.55)
        self.trans = max(0.0, getattr(self, 'trans', 0.0) - dt / 1.4)
        self.last_foot = foot
        return self.frame()

    def _idle(self, dt, present, keys):
        if 'start' in keys or self.present_t >= T_PRESENCE:
            self.goto('ACT1')

    def _act1(self, dt, foot):
        nav = self.by_key['act1']
        if self.noreroute_t < 0:
            self.nav_t = min(1.0, self.nav_t + dt / ACT1_DRIVE)
        self.revealed[nav.id][0] = self.nav_t
        self.dev_cool = max(0.0, self.dev_cool - dt)
        if self.noreroute_t < 0 and foot in ('L', 'R') and self.last_foot != foot and self.dev_cool <= 0 and self.st > 1.2:
            self.dev_count += 1
            self.dev_cool = DEV_COOLDOWN
            self.alert = 1.0
            self.alert_side = foot
            self.cmds.append(foot)                 # 이탈한 쪽 발 진동
            self.cues += ['sfx_deviate', 'v_deviate']
            br = self._pick_branch(self.nav_t, foot)
            if br is not None:
                self.revealed[br.id] = [0.0, 1.0, 2.0, 1.0]
            if self.dev_count >= ACT1_NEED:
                self.noreroute_t = 0.0
                self.cues += ['v_noreroute']
                self.cmds.append('B')
        for pid, v in self.revealed.items():
            if v[2] >= 2.0:
                v[0] = min(1.0, v[0] + dt / 2.2)
        if self.noreroute_t >= 0:
            self.noreroute_t += dt
            if self.noreroute_t > NOREROUTE_HOLD:
                self.goto('ACT2')
        elif self.nav_t >= 1.0:
            if not self.arrived:
                self.arrived = True
                self.arrive_t = self.st
                self.cues += ['v_arrive']
            elif self.st - self.arrive_t > 3.5:
                self.goto('ACT2')

    def _pick_branch(self, t, side):
        best, bd = None, 9
        for b in self.branches:
            if b.m.get('side') != side or b.id in self.revealed:
                continue
            d = abs(b.m.get('frac', 0) - t)
            if d < bd:
                best, bd = b, d
        if best is None:
            for b in self.branches:
                if b.id not in self.revealed:
                    return b
        return best

    def persona_phase(self):
        per = P_INTRO + P_WALK + P_OUTRO
        i = int(self.st // per)
        return i, self.st - i * per

    def _act2(self, dt):
        i, lt = self.persona_phase()
        if i >= 3:
            self.goto('ACT3')
            return
        if i != self.persona_i:
            self.persona_i = i
            p = self.by_key[self.persona_keys[i]]
            self.revealed[p.id] = [0.0, 1.0, 1.0, 1.0]
            for pid, v in self.revealed.items():     # 앞 사람의 길은 은은하게 남김
                if pid != p.id:
                    v[1] = 0.55
                    v[3] = 0.0
            self.cmds.append(PERSONAS[i]['vib'])
            self.cues += ['sfx_card']
        p = self.by_key[self.persona_keys[i]]
        prog = smooth(clamp((lt - P_INTRO) / P_WALK)) if lt > P_INTRO else 0.0
        prog = clamp((lt - P_INTRO) / P_WALK) * 0.15 + prog * 0.85 if lt > P_INTRO else 0.0
        self.revealed[p.id][0] = prog
        # 갈림길 → 왼발/오른발
        for k, ev in enumerate(p.turns):
            key = (p.id, k)
            if key not in self.turn_fired and prog >= ev['t']:
                self.turn_fired.add(key)
                self.cmds.append(ev['dir'].lower())
                self.cues.append('sfx_turn_' + ev['dir'])
        if lt > P_INTRO + P_WALK and ('end', i) not in self.turn_fired:
            self.turn_fired.add(('end', i))
            self.cmds.append('S')

    def _act3(self, dt):
        t = self.st
        for v in self.revealed.values():
            v[0] = 1.0
            v[1] = lerp(v[1], 1.0, clamp(dt * 0.6))
            v[3] = 0.0
            if v[2] == 2.0:
                v[2] = 3.0
        # 노란길 전부 (안 쓴 변형까지) 별자리로 떠오름
        if t > 6.0:
            for p in self.paths:
                if p.m['kind'] == 'persona' and p.id not in self.revealed:
                    self.revealed[p.id] = [1.0, 0.0, 1.0, 0.0]
            for p in self.paths:
                if p.m['kind'] == 'persona' and p.key not in self.persona_keys:
                    v = self.revealed[p.id]
                    v[1] = min(0.45, v[1] + dt * 0.08)
        led = int(clamp((t - 9.0) / 8.0) * 9)
        if led != self.led:
            self.led = led
            self.cmds.append(chr(ord('a') + led))      # 구두 LED 밝기 a(꺼짐)~j(최대)
        if t > ACT3_LEN:
            self.goto('IDLE')

    # ------------------------------------------------ 출력
    def frame(self):
        s, t = self.state, self.st
        T = self.time
        cam = self.cam
        look = [0.0, 0.0, T, 1.0]           # warm, night, time, building alpha
        fog = [self.center[0], self.center[1], 14.0, 1.0]
        path_glob = [T, 0.0, 1.0, 1.0]       # time, star, brightness, width
        traffic = [0.0, T, 1.0, 0.0]
        lights = [1.0, 0.0, T, 0.0]
        grade = [0.0, 0.0, T, self.alert]    # warm, night, time, alert
        fade = [1.0, 0.0, 0.0, 0.0]          # x 장면 밝기, y 흰 플래시, z 색수차, w 막 전환 디졸브
        tilt = [0.45, 0.12, 10.0, 0.8]       # 틸트시프트: 초점 높이, 띠 반폭, 최대 블러px, 세기
        hud = {}
        ease = 1.0 - math.exp(-2.2 * 1 / 60.0)

        d = self.data
        ticker = '광화문·덕수궁  ·  %s  ·  %s℃  ·  인구 %s  ·  도로 %s' % (
            (d.get('w_time') or '—')[-5:], ('%.1f' % d['temp']) if 'temp' in d else '—', d.get('congest', '—'), d.get('road_idx', '—'))
        hud['scrim_top'] = {'a': 1.0}
        hud['osm'] = {'text': '지도 © OpenStreetMap contributors · 데이터 서울 열린데이터광장', 'a': 0.55}
        hud['ticker'] = {'text': '● LIVE  ' + ticker if d.get('ok') else '○ OFFLINE  저장된 데이터', 'a': 0.75}

        if s == 'IDLE':
            yaw = T * 0.035
            tgt = {'x': self.center[0], 'y': self.center[1] - 0.5, 'yaw': yaw, 'pitch': 0.78, 'dist': 17.0, 'fov': 36.0}
            look = [0.15, 0.85, T, 0.9]
            lights = [1.1, 0.75, T, 0.0]
            path_glob = [T, 0.65, 0.5, 0.9]
            traffic[0] = 0.35
            grade = [0.2, 0.85, T, 0.0]
            fog[2] = 24.0
            pulse = 0.6 + 0.4 * math.sin(T * 1.6)
            hud['title'] = {'text': 'RED SHOES', 'a': 1.0}
            hud['scrim_center'] = {'a': 0.8}
            hud['subtitle'] = {'text': '길致 · 누구의 최적인가?', 'a': 0.85}
            hud['prompt'] = {'text': '은색 구두를 신고, 발판 위에 서 주세요', 'a': pulse}
            if self.present_t > 0:
                hud['prompt'] = {'text': '발을 찾았습니다 · 잠시만 그대로', 'a': 1.0}
            # 대기 중에는 모든 노란길이 은은하게
            pd = self.path_table(idle=True)
            self._cam_follow(tgt, 0.02)
            fade[3] = smooth(getattr(self, 'trans', 0.0))
            return self._pack(look, fog, path_glob, traffic, lights, grade, fade, hud, pd, tilt)

        if s == 'ACT1':
            nav = self.by_key['act1']
            x, y, yaw = nav.at(self.nav_t)
            ahead = 1.4
            tgt = {'x': x + math.sin(yaw) * ahead, 'y': y + math.cos(yaw) * ahead, 'yaw': yaw, 'pitch': 0.95, 'dist': 5.2, 'fov': 40.0}
            k = 0.05 if t > 0.5 else 1.0
            self._cam_follow(tgt, k, yaw_k=0.035)
            look = [0.0, 0.0, T, 1.0]
            fog[0], fog[1], fog[2] = x, y, 9.0
            traffic[0] = 0.45
            grade = [0.0, 0.0, T, self.alert * 0.7]
            fade[0] = smooth(t / 1.2)
            fade[2] = self.alert * 0.8
            left = nav.len_m * (1 - self.nav_t)
            hud['act'] = {'text': '1막 · 최적의 세계', 'a': 0.8}
            hud['nav'] = {'text': '경복궁역 → 시청역  ·  최단 경로  ·  남은 거리 %dm  ·  도보 %d분' % (left, max(1, round(left / 75))), 'a': 1.0}
            if self.alert > 0.02:
                hud['alert'] = {'text': '경로를 이탈했습니다', 'a': clamp(self.alert * 2.2), 'side': self.alert_side}
                hud['alert_sub'] = {'text': '이탈 %d / %d' % (self.dev_count, ACT1_NEED), 'a': clamp(self.alert * 2.2)}
            if self.noreroute_t >= 0:
                a = smooth(self.noreroute_t / 0.6) * (1 - smooth((self.noreroute_t - NOREROUTE_HOLD + 0.7) / 0.7))
                hud['noreroute'] = {'text': '재탐색하지 않습니다.', 'a': a}
                hud['alert'] = {'text': '', 'a': 0.0}
                fade[1] = 0.25 * math.exp(-self.noreroute_t * 3)
                look[0] = smooth((self.noreroute_t - 1.5) / 2.0) * 0.6
                grade[0] = look[0]
            if self.arrived:
                hud['noreroute'] = {'text': '목적지에 도착했습니다. 그런데, 누구의 최적일까요?', 'a': smooth((t - self.arrive_t) / 0.6)}
            tilt = [0.30, 0.09, 13.0, 1.0]
            fade[3] = smooth(getattr(self, 'trans', 0.0))
            return self._pack(look, fog, path_glob, traffic, lights, grade, fade, hud, self.path_table(), tilt)

        if s == 'ACT2':
            i, lt = self.persona_phase()
            i = min(i, 2)
            p = self.by_key[self.persona_keys[i]]
            prog = self.revealed.get(p.id, [0.0])[0]
            x, y, yaw = p.at(max(prog, 0.002))
            ahead = 1.0
            intro = lt < P_INTRO
            tgt = {'x': x + math.sin(yaw) * ahead, 'y': y + math.cos(yaw) * ahead, 'yaw': yaw,
                   'pitch': 0.86 if not intro else 0.80, 'dist': 7.0 if not intro else 8.5, 'fov': 40.0}
            self._cam_follow(tgt, 0.035 if t > 0.3 else 1.0, yaw_k=0.018)
            w = smooth(t / 2.5)
            look = [w, 0.0, T, 1.0]
            fog[0], fog[1], fog[2] = x, y, 12.0
            traffic[0] = 0.7
            lights = [1.0, 0.18 * w, T, 0.0]
            grade = [w, 0.0, T, 0.0]
            fade[0] = 1.0
            per = PERSONAS[i]
            ca = smooth(lt / 0.8) * (1 - smooth((lt - (P_INTRO + P_WALK + P_OUTRO - 0.6)) / 0.6))
            line, rule = self.persona_lines[i]
            hud['act'] = {'text': '2막 · 각자의 길', 'a': 0.8}
            hud['p_no'] = {'text': per['no'], 'a': ca}
            hud['p_name'] = {'text': per['name'], 'a': ca}
            hud['p_crit'] = {'text': per['crit'], 'a': ca * 0.9}
            hud['p_data'] = {'text': '● ' + line, 'a': ca}
            hud['p_rule'] = {'text': '→ ' + rule, 'a': ca * smooth((lt - 1.0) / 1.0)}
            hud['p_quote'] = {'text': per['quote'], 'a': ca * smooth((lt - P_INTRO - 3.0) / 1.2)}
            hud['p_img'] = {'index': i, 'a': 0.0}   # AI 초상 이미지는 쓰지 않음 (포인트 클라우드 톤 유지)
            hud['scrim_card'] = {'a': ca}
            hud['p_dist'] = {'text': '%dm 걸음' % (p.len_m * prog), 'a': ca * smooth((lt - P_INTRO) / 1.0)}
            tilt = [0.34, 0.10, 15.0, 1.0]
            fade[3] = smooth(getattr(self, 'trans', 0.0))
            return self._pack(look, fog, path_glob, traffic, lights, grade, fade, hud, self.path_table(), tilt)

        # ACT3
        rise = smooth(t / 9.0)
        night = smooth((t - 2.0) / 8.0)
        cx, cy = self.center
        tgt = {'x': cx, 'y': cy - 0.3, 'yaw': self.cam['yaw'] * (1 - rise) + (0.25 + t * 0.012) * rise,
               'pitch': lerp(0.86, 0.40, rise), 'dist': lerp(8.0, 21.0, rise), 'fov': 38.0}
        self._cam_follow(tgt, 0.03, yaw_k=0.03)
        look = [lerp(1.0, 0.3, night), night, T, lerp(1.0, 0.55, night)]
        fog = [cx, cy, lerp(12.0, 26.0, rise), 1.0]
        path_glob = [T, smooth((t - 5.0) / 6.0), 1.0, lerp(1.0, 0.75, rise)]
        traffic[0] = lerp(0.7, 0.25, night)
        lights = [lerp(0.9, 1.8, rise), night, T, 0.0]
        grade = [lerp(1.0, 0.35, night), night, T, 0.0]
        fade[0] = 1.0 - smooth((t - ACT3_LEN + 2.5) / 2.5)
        hud['act'] = {'text': '3막 · 줌아웃', 'a': 0.8 * (1 - smooth((t - 10) / 2))}
        hud['line1'] = {'text': LINE1, 'a': smooth((t - 14.0) / 1.5) * (1 - smooth((t - ACT3_LEN + 4) / 2))}
        hud['line2'] = {'text': LINE2, 'a': smooth((t - 17.5) / 1.5) * (1 - smooth((t - ACT3_LEN + 4) / 2))}
        hud['credit'] = {'text': 'RED SHOES  ·  김서원  ·  2026', 'a': smooth((t - 24.0) / 2.0) * (1 - smooth((t - ACT3_LEN + 3) / 2))}
        hud['shoe'] = {'a': smooth((t - 9.0) / 8.0)}
        hud['scrim_center'] = {'a': max(hud['line1']['a'], hud['line2']['a']) * 0.9}
        tilt = [lerp(0.34, 0.5, rise), lerp(0.10, 0.2, rise), lerp(15.0, 9.0, rise), 1.0]
        fade[3] = smooth(getattr(self, 'trans', 0.0))
        return self._pack(look, fog, path_glob, traffic, lights, grade, fade, hud, self.path_table(), tilt)

    def _cam_follow(self, tgt, k, yaw_k=None):
        c = self.cam
        yk = k if yaw_k is None else yaw_k
        for key in ('x', 'y', 'pitch', 'dist', 'fov'):
            c[key] = lerp(c[key], tgt[key], k)
        c['yaw'] = ang_lerp(c['yaw'], tgt['yaw'], yk)

    def camera_eye(self):
        """카메라 위치/목표 (월드 단위)"""
        c = self.cam
        fx, fy = math.sin(c['yaw']), math.cos(c['yaw'])
        p = c['pitch']        # 0 = 바로 위에서 내려다봄, π/2 = 수평
        eye = (c['x'] - fx * c['dist'] * math.sin(p), c['y'] - fy * c['dist'] * math.sin(p), c['dist'] * math.cos(p))
        return eye, (c['x'], c['y'], 0.0), (fx, fy, 0.0)

    def path_table(self, idle=False):
        """sPathData 2행 × N열: 행0 (진행, 밝기, 모드, 머리), 행1 (r, g, b, 길이km)"""
        row0, row1 = [], []
        for p in self.paths:
            kind = p.m['kind']
            if idle:
                v = [1.0, 0.0, 1.0, 0.0]
                if kind == 'persona':
                    v = [1.0, 0.55, 1.0, 0.0]
            else:
                v = self.revealed.get(p.id, [0.0, 0.0, 0.0, 0.0])
            mode = v[2]
            if kind == 'nav':
                col = C_NAV
                if self.state == 'ACT2':
                    v = [v[0], 0.25, 0.0, 0.0]
                elif self.state == 'ACT3':
                    v = [1.0, 0.18, 1.0, 0.0]
                    col = C_GOLD
            elif kind == 'branch':
                col = C_RED if mode < 2.5 else C_GOLD
            else:
                pi = int(p.key[1]) - 1
                col = C_P[pi]
            row0.append(tuple(float(x) for x in v))
            row1.append((col[0], col[1], col[2], p.len_m / 1000.0))
        return row0, row1

    def _pack(self, look, fog, path_glob, traffic, lights, grade, fade, hud, pd, tilt=(0.45, 0.12, 10.0, 0.8)):
        eye, tgt, fwd = self.camera_eye()
        # 포인트 클라우드: 카메라가 바라보는 지점에서 라이다 스캔 링이 주기적으로 퍼져 나감
        T = look[2]
        period, reach, power = {'IDLE': (7.0, 9.0, 0.9), 'ACT1': (4.5, 6.0, 1.0),
                                'ACT2': (6.0, 7.0, 0.6), 'ACT3': (9.0, 18.0, 0.45)}.get(self.state, (6.0, 8.0, 0.7))
        ph = (T % period) / period
        scan = [tgt[0], tgt[1], ph * reach, power * (1.0 - ph) ** 0.6]
        pc = [1.25, look[3], T, look[1]]
        flash = fade[1] if len(fade) > 1 else 0.0
        st = self.state
        # 점 흐름: 평소엔 숨 쉬듯 미세하게, 길을 벗어나는 순간 도시가 흐트러짐
        flow = [0.003 + 0.05 * flash + (0.004 if st == 'ACT3' else 0.0), 6.0, T, 0.0]
        # 오로라 커튼: 막마다 높이 (가까이서 걷는 1막은 낮게, 하늘에서 내려다보는 3막은 높게)
        ch = {'IDLE': 0.38, 'ACT1': 0.14, 'ACT2': 0.26, 'ACT3': 0.65}.get(st, 0.3)
        curtain = [T, ch, 0.05 if st == 'ACT3' else 0.025, 0.0]   # 오로라 커튼 끔 (레퍼런스 1개: 포인트 클라우드만)
        dec = {'IDLE': 0.86, 'ACT1': 0.72, 'ACT2': 0.68, 'ACT3': 0.9}.get(st, 0.8)
        # 이동 동선: 노란 길이 지나간 자리에 잔상이 화면 밖으로 퍼지며 키아트의 회색·청회색으로 식어 감
        fbk = {'IDLE': (0.9, 0.0025), 'ACT1': (0.8, 0.0015), 'ACT2': (0.78, 0.0012), 'ACT3': (0.92, 0.0035)}.get(st, (0.86, 0.002))
        star = path_glob[1] if len(path_glob) > 1 else 0.0
        # 마지막엔 잔상이 걷히고 길이 또렷한 별로 남도록
        fbk = (lerp(fbk[0], 0.7, star), lerp(fbk[1], 0.0005, star))
        fbon = (1.0 - min(1.0, fade[3] * 2.0) if len(fade) > 3 else 1.0) * (1.0 - smooth(clamp((star - 0.25) / 0.3, 0.0, 1.0)))
        feedback = [fbk[0], fbk[1], T, fbon]   # 별이 뜨면 잔상을 완전히 걷어 별만 또렷하게
        fbtint = [0.38, 0.40, 0.384, 0.035]   # 잔상은 키아트 #616662 쪽으로 천천히 식음
        # 밤의 도시로 통일: 2막의 노을빛·1막의 붉은 경고를 거의 빼고 차분한 야경 톤 유지
        look = [look[0] * 0.2, look[1], look[2], look[3]]
        grade = [grade[0] * 0.2, grade[1], grade[2], grade[3] * 0.35]
        if MINIMAL_TEXT:
            hud = self._minimal_hud(hud)
        return {
            'uScan': scan, 'uPC': pc, 'uFlow': flow, 'uCurtain': curtain, 'uFeedback': feedback, 'uFbTint': fbtint,
            'state': self.state, 'st': self.st,
            'cam': dict(self.cam), 'eye': eye, 'target': tgt, 'fwd': fwd,
            'uLook': look, 'uFog': fog, 'uPath': path_glob, 'uTraffic': traffic, 'uLight': lights,
            'uGrade': grade, 'uFade': fade, 'uTilt': list(tilt), 'hud': hud, 'paths': pd,
            'cmds': list(self.cmds), 'cues': list(self.cues), 'bg': self.bg_color(look),
        }

    def _minimal_hud(self, hud):
        # 꼭 필요한 글만: 지도 출처(라이선스), 대기 중 안내 한 줄(관객이 발판에 서도록), 마지막 문장(작품의 메시지)
        keep = {'osm', 'credit'}
        if self.state == 'IDLE':
            keep |= {'prompt'}
        if self.state == 'ACT3':
            keep |= {'line1', 'line2'}
        out = {}
        for k, e in hud.items():
            if k in keep:
                out[k] = e
            elif isinstance(e, dict):
                e = dict(e); e['a'] = 0.0
                if k == 'scrim_center' and self.state == 'ACT3':
                    e['a'] = hud[k].get('a', 0.0) * 0.6
                out[k] = e
            else:
                out[k] = e
        if 'title' in out and isinstance(out['title'], dict):
            out['title'] = dict(out['title'])
        return out

    def bg_color(self, look):
        # 키아트(횡단보도 포스터)의 아스팔트 색 #2d3836 · #1a2223 을 어둡게 깐 배경
        cold = (0.034, 0.042, 0.060); warm = (0.040, 0.044, 0.058); night = (0.014, 0.017, 0.032)
        w, n = look[0], look[1]
        return tuple(lerp(lerp(cold[i], warm[i], w), night[i], n) for i in range(3))


def load_routes(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)
