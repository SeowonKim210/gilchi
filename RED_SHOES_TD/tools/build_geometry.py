"""
RED SHOES — 지오메트리/경로 빌더 (개발 PC에서 1회 실행, 결과물은 geo/ 와 data/routes.json)

입력 : data/osm_gwanghwamun.json (OpenStreetMap, 광화문·덕수궁 일대)
       data/citydata_sample.json  (서울 실시간 도시데이터 — 교통 링크 좌표)
출력 : geo/buildings.obj   건물 압출 메시   uv = (벽 높이비 0..1, 높이/100m, 종류)
       geo/ground.obj      공원·물·궁궐 바닥   uv.z = 0 공원 / 1 물 / 2 궁궐·사적
       geo/roads.obj       도로 리본          uv.z = 0 보행로 / 1 골목 / 2 간선
       geo/traffic.obj     실시간 교통 링크    uv.z = 링크 인덱스, uv.x = 링크 진행 방향
       geo/paths.obj       모든 경로 리본      uv = (누적 거리 0..1, 폭 0..1, 경로 ID)
       geo/lights.obj      3막 도시 불빛 점    uv = (랜덤, 높이, 종류)
       data/routes.json    경로 메타 (길이, 갈림길 L/R 이벤트, 1막 이탈 갈래, 카메라 키)

좌표계 : x = 동(東), y = 북(北), z = 위. 단위 1.0 = 100 m. 원점 = 광화문사거리 부근.
"""
import json, math, os, random, sys
import numpy as np
import networkx as nx
import shapely
from shapely.geometry import Polygon, LineString, Point
from shapely.strtree import STRtree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'data')
GEO = os.path.join(ROOT, 'geo'); os.makedirs(GEO, exist_ok=True)
DATA = os.path.join(ROOT, 'data'); os.makedirs(DATA, exist_ok=True)

LON0, LAT0 = 126.9770, 37.5700
KX = math.cos(math.radians(LAT0)) * 111320.0
KY = 110540.0
U = 100.0  # meters per unit
rnd = random.Random(7)

def proj(lon, lat):
    return ((lon - LON0) * KX, (lat - LAT0) * KY)   # meters

osm = json.load(open(os.path.join(SRC, 'osm_gwanghwamun.json'), encoding='utf-8'))
city = json.load(open(os.path.join(SRC, 'citydata_sample.json'), encoding='utf-8'))['CITYDATA']

nodes = {}
for e in osm['elements']:
    if e['type'] == 'node':
        nodes[e['id']] = proj(e['lon'], e['lat'])
ways = [e for e in osm['elements'] if e['type'] == 'way']

# 표시 영역 (m)
XMIN, XMAX, YMIN, YMAX = -880, 880, -1080, 1040

# ---------------------------------------------------------------- polygons
def way_poly(w):
    pts = [nodes[n] for n in w['nodes'] if n in nodes]
    if len(pts) < 4 or w['nodes'][0] != w['nodes'][-1]:
        return None
    try:
        p = Polygon(pts)
        if not p.is_valid:
            p = p.buffer(0)
        if p.is_empty or p.area < 4:
            return None
        return p
    except Exception:
        return None

HISTORIC_NAMES = set('사정전 근정전 비현각 자선당 수정전 석어당 덕홍전 준명당 중화전 즉조당 중화문 광화문 흥화문 자정문 태령전 숭정전 숭정문 대한문 유화문 정관헌 돈덕전 동십자각 사정문 기념비전 함녕전 석조전'.split())

buildings, greens, waters, palaces = [], [], [], []
for w in ways:
    t = w.get('tags', {})
    if 'building' in t:
        p = way_poly(w)
        if p is None:
            continue
        h = None
        try:
            if 'height' in t:
                h = float(str(t['height']).replace('m', '').strip())
            elif 'building:levels' in t:
                h = float(t['building:levels']) * 3.4 + 1.5
        except Exception:
            h = None
        kind = 0
        name = t.get('name', '')
        if name in HISTORIC_NAMES or t.get('historic') or t.get('building') in ('temple', 'shrine'):
            kind = 1
        if h is None:
            a = p.area
            if kind == 1:
                h = 11
            elif a < 120:
                h = rnd.uniform(6, 11)
            elif a < 600:
                h = rnd.uniform(10, 24)
            elif a < 2500:
                h = rnd.uniform(18, 48)
            else:
                h = rnd.uniform(35, 85)
        if name in ('교보생명빌딩', 'KT광화문빌딩 West', '현대해상빌딩', '정부서울청사', 'SK 서린빌딩', '서울특별시청', '롯데호텔서울'):
            kind = 2
        buildings.append((p, max(4.0, min(h, 140.0)), kind, name))
    elif t.get('leisure') in ('park', 'garden') or t.get('landuse') in ('grass', 'recreation_ground'):
        p = way_poly(w)
        if p is not None:
            greens.append(p)
    elif t.get('natural') == 'water' or t.get('waterway') in ('riverbank',):
        p = way_poly(w)
        if p is not None:
            waters.append(p)
    elif t.get('historic') in ('castle', 'palace', 'archaeological_site', 'city_gate', 'ruins'):
        p = way_poly(w)
        if p is not None:
            palaces.append(p)

# 청계천 물길 (line → buffer)
for w in ways:
    t = w.get('tags', {})
    if t.get('waterway') == 'river' and t.get('name') == '청계천':
        pts = [nodes[n] for n in w['nodes'] if n in nodes]
        if len(pts) > 1:
            waters.append(LineString(pts).buffer(7, cap_style=2))
print('buildings', len(buildings), 'greens', len(greens), 'waters', len(waters), 'palaces', len(palaces))

green_tree = STRtree(greens + palaces)
water_union = shapely.union_all(waters) if waters else Polygon()

# ---------------------------------------------------------------- graph
EXCL = {'busway', 'construction', 'corridor', 'proposed', 'raceway', 'bus_stop', 'platform', 'elevator', 'motorway', 'motorway_link'}
MAJOR = {'primary', 'secondary', 'trunk', 'primary_link', 'secondary_link', 'trunk_link'}
MID = {'tertiary', 'tertiary_link', 'unclassified'}
FOOT = {'footway', 'pedestrian', 'path', 'steps', 'living_street', 'cycleway', 'track'}

G = nx.Graph()
road_lines = []   # (pts, cls)
for w in ways:
    t = w.get('tags', {})
    hw = t.get('highway')
    if not hw or hw in EXCL:
        continue
    name = t.get('name', '')
    if t.get('tunnel') in ('yes', 'building_passage') and hw not in FOOT:
        continue
    if t.get('indoor') == 'yes' or '지하' in name or 'Underground' in name:
        continue
    try:
        if int(t.get('layer', '0')) < 0:
            continue
    except Exception:
        pass
    ids = [n for n in w['nodes'] if n in nodes]
    if len(ids) < 2:
        continue
    cls = 2 if hw in MAJOR else (1 if hw in MID or hw in ('residential', 'service') else 0)
    if t.get('area') == 'yes':
        continue
    road_lines.append(([nodes[n] for n in ids], cls if hw not in ('footway', 'path', 'steps', 'cycleway') else 0, hw))
    for a, b in zip(ids[:-1], ids[1:]):
        pa, pb = nodes[a], nodes[b]
        L = math.dist(pa, pb)
        if L <= 0:
            continue
        mid = Point((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
        near_green = len(green_tree.query(mid.buffer(25))) > 0
        near_water = water_union.distance(mid) < 30 if not water_union.is_empty else False
        G.add_edge(a, b, length=L, hw=hw, name=name, major=hw in MAJOR, mid=hw in MID,
                   foot=hw in FOOT, steps=hw == 'steps', plaza=(name == '광화문광장' or hw == 'pedestrian'),
                   green=near_green, water=near_water,
                   stonewall=name in ('덕수궁길',), jeongdong=('정동' in name))

# 가장 큰 연결 성분만
cc = max(nx.connected_components(G), key=len)
G = G.subgraph(cc).copy()
node_ids = list(G.nodes)
node_xy = np.array([nodes[n] for n in node_ids])
print('graph', G.number_of_nodes(), G.number_of_edges())

def nearest(lon=None, lat=None, xy=None):
    if xy is None:
        xy = proj(lon, lat)
    d = np.hypot(node_xy[:, 0] - xy[0], node_xy[:, 1] - xy[1])
    return node_ids[int(np.argmin(d))]

def route(seq, wfun):
    out = []
    for a, b in zip(seq[:-1], seq[1:]):
        p = nx.shortest_path(G, a, b, weight=lambda u, v, d: wfun(d))
        out += p if not out else p[1:]
    return out

def plen(path):
    return sum(math.dist(nodes[a], nodes[b]) for a, b in zip(path[:-1], path[1:]))

# 주요 지점
SUB = {s['SUB_STN_NM']: (float(s['SUB_STN_X']), float(s['SUB_STN_Y'])) for s in city['SUB_STTS']}
A = nearest(*SUB.get('경복궁', (126.97353, 37.575762)))          # 출발: 경복궁역
B = nearest(*SUB.get('시청', (126.977088, 37.565715)))           # 도착: 시청역(대한문 앞)
P = {
    'gwanghwamun_plaza': nearest(126.97690, 37.57250),   # 광화문광장 중앙
    'saemunan_west':     nearest(126.97050, 37.57040),   # 새문안로 서쪽 (잘못 든 길)
    'gwanghwamun_x':     nearest(126.97690, 37.57090),   # 광화문사거리
    'dorym_alley':       nearest(126.97470, 37.57280),   # 세종문화회관 뒤 골목
    'overshoot':         nearest(126.97900, 37.56610),   # 시청 지나침
    'cheonggye_plaza':   nearest(126.97850, 37.56920),   # 청계광장
    'gwangtonggyo':      nearest(126.98120, 37.56890),   # 광통교 방향
    'seoul_plaza':       nearest(126.97800, 37.56650),   # 서울광장
    'stonewall':         nearest(126.97470, 37.56570),   # 덕수궁 돌담길
    'jeongdong':         nearest(126.97150, 37.56630),   # 정동길
    'jeongdong_park':    nearest(126.97300, 37.56760),   # 정동공원 쪽
    'cheongjin_alley':   nearest(126.97990, 37.57180),   # 청진동 골목
    'mugyo_alley':       nearest(126.98060, 37.56820),   # 무교동·다동 골목
    'dadong':            nearest(126.98150, 37.56740),   # 다동길
    'bukchang':          nearest(126.97920, 37.56420),   # 북창동 골목
}

def w_short(d):
    return d['length']

def w_p1(d, crowd):
    m = 1.0
    if crowd and (d['plaza'] or d['major']):
        m = 3.0
    return d['length'] * m * (1.4 if d['steps'] else 1.0)

def w_p2(d):
    m = 1.0
    if d['green'] or d['water'] or d['stonewall'] or d['jeongdong'] or d['plaza']:
        m = 0.45
    if d['major']:
        m *= 1.6
    return d['length'] * m

def w_p3(d, strong):
    m = 1.0
    if d['major']:
        m = 9.0 if strong else 5.0
    elif d['mid']:
        m = 3.0 if strong else 2.0
    elif d['plaza']:
        m = 6.0
    elif d['hw'] in ('service', 'residential', 'footway', 'living_street'):
        m = 0.7
    return d['length'] * m

routes = {}
routes['act1'] = route([A, B], w_short)
# P1 취준생: 처음 가는 길 — 잘못 든 길(새문안로) → 되돌아옴 → 지나쳤다가 돌아옴
routes['p1_calm'] = route([A, P['gwanghwamun_plaza'], P['gwanghwamun_x'], P['saemunan_west'], P['gwanghwamun_x'], P['overshoot'], B], lambda d: w_p1(d, False))
routes['p1_crowd'] = route([A, P['dorym_alley'], P['saemunan_west'], P['gwanghwamun_x'], P['overshoot'], B], lambda d: w_p1(d, True))
# P2 대학생: 자체 휴강 산책 — 쾌적하면 길게(청계천·돌담길·정동길), 불쾌하면 짧게
routes['p2_long'] = route([A, P['gwanghwamun_plaza'], P['cheonggye_plaza'], P['gwangtonggyo'], P['cheonggye_plaza'], P['seoul_plaza'], P['stonewall'], P['jeongdong'], P['jeongdong_park'], B], w_p2)
routes['p2_short'] = route([A, P['gwanghwamun_plaza'], P['cheonggye_plaza'], P['seoul_plaza'], B], w_p2)
# P3 신입사원: 마주치기 싫은 퇴근길 — 대로를 피해 골목으로 꼬불꼬불
routes['p3_mild'] = route([A, P['cheongjin_alley'], P['mugyo_alley'], B], lambda d: w_p3(d, False))
routes['p3_strong'] = route([A, P['cheongjin_alley'], P['mugyo_alley'], P['dadong'], P['bukchang'], B], lambda d: w_p3(d, True))
for k, v in routes.items():
    print('route', k, len(v), 'nodes', round(plen(v)), 'm')

# ---------------------------------------------------------------- polyline helpers
def to_xy(path):
    pts = [nodes[n] for n in path]
    out = [pts[0]]
    for p in pts[1:]:
        if math.dist(p, out[-1]) > 0.5:
            out.append(p)
    return np.array(out, float)

def resample(pts, step):
    seg = np.hypot(*(pts[1:] - pts[:-1]).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    n = max(2, int(s[-1] / step) + 1)
    t = np.linspace(0, s[-1], n)
    x = np.interp(t, s, pts[:, 0]); y = np.interp(t, s, pts[:, 1])
    return np.stack([x, y], 1)

def cumlen(pts):
    seg = np.hypot(*(pts[1:] - pts[:-1]).T)
    return np.concatenate([[0], np.cumsum(seg)])

def normals(pts):
    d = np.zeros_like(pts)
    d[1:-1] = pts[2:] - pts[:-2]
    d[0] = pts[1] - pts[0]; d[-1] = pts[-1] - pts[-2]
    d /= np.maximum(np.hypot(d[:, 0], d[:, 1])[:, None], 1e-9)
    return np.stack([-d[:, 1], d[:, 0]], 1)

def smooth(pts, it=2):
    p = pts.copy()
    for _ in range(it):
        q = p.copy()
        q[1:-1] = 0.25 * p[:-2] + 0.5 * p[1:-1] + 0.25 * p[2:]
        p = q
    return p

def human_trace(path, seed, amp=2.4, back_offset=5.5):
    """노드 경로 → 사람이 걸은 GPS 궤적처럼: 재샘플 + 저주파 흔들림 + 되돌아온 구간은 옆으로 비켜 그리기"""
    r = random.Random(seed)
    # 같은 간선을 되돌아오면 반대쪽 보도로 비켜 그림
    used = {}
    segs = []
    for a, b in zip(path[:-1], path[1:]):
        key = frozenset((a, b))
        side = used.get(key, 0)
        used[key] = side + 1
        segs.append((a, b, side))
    pts, offs = [], []
    for a, b, side in segs:
        pa, pb = np.array(nodes[a]), np.array(nodes[b])
        L = np.linalg.norm(pb - pa)
        if L < 0.3:
            continue
        n = max(2, int(L / 4))
        for i in range(n):
            t = i / n
            pts.append(pa + (pb - pa) * t)
            offs.append(back_offset * side)
    pts.append(np.array(nodes[path[-1]])); offs.append(offs[-1] if offs else 0)
    pts = np.array(pts); offs = np.array(offs, float)
    offs = np.convolve(np.pad(offs, 6, mode='edge'), np.ones(13) / 13, mode='valid')
    nrm = normals(smooth(pts, 3))
    s = cumlen(pts)
    ph = [r.uniform(0, 6.28) for _ in range(3)]
    wob = amp * (0.6 * np.sin(s / 37 + ph[0]) + 0.3 * np.sin(s / 13 + ph[1]) + 0.15 * np.sin(s / 5.3 + ph[2]))
    pts = pts + nrm * (wob + offs)[:, None]
    return smooth(pts, 2)

def crisp(path):
    pts = to_xy(path)
    return resample(pts, 3.0) if len(pts) > 1 else pts

def simplify(pts, tol):
    ls = LineString(pts).simplify(tol, preserve_topology=False)
    return np.array(ls.coords)

def turn_events(pts, min_angle=38, min_gap=35):
    """경로를 따라 방향이 크게 꺾이는 지점 → (진행비 0..1, 'L'|'R')"""
    simp = simplify(pts, 7.0)
    s_full = cumlen(pts); total = s_full[-1]
    ev = []
    last_s = -1e9
    for i in range(1, len(simp) - 1):
        a = simp[i] - simp[i - 1]; b = simp[i + 1] - simp[i]
        if np.linalg.norm(a) < 8 or np.linalg.norm(b) < 8:
            continue
        ang = math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a @ b))
        if abs(ang) < min_angle:
            continue
        d = np.hypot(pts[:, 0] - simp[i][0], pts[:, 1] - simp[i][1])
        si = s_full[int(np.argmin(d))]
        if si - last_s < min_gap:
            continue
        last_s = si
        ev.append({'t': round(float(si / total), 4), 'dir': 'L' if ang > 0 else 'R', 'deg': round(abs(ang))})
    return ev

# ---------------------------------------------------------------- act1 이탈 갈래
act1_pts = crisp(routes['act1'])
act1_set = set(routes['act1'])
branches = []
s_act1 = cumlen(act1_pts)
for frac in [0.10, 0.22, 0.34, 0.46, 0.58, 0.70, 0.82, 0.92]:
    target = act1_pts[min(len(act1_pts) - 1, int(np.searchsorted(s_act1, s_act1[-1] * frac)))]
    # 경로 위 노드 중 가까운 분기 노드 탐색
    cand = sorted(routes['act1'], key=lambda n: math.dist(nodes[n], target))
    i0 = min(len(act1_pts) - 2, int(np.searchsorted(s_act1, s_act1[-1] * frac)))
    head = act1_pts[i0 + 1] - act1_pts[i0]; head /= (np.linalg.norm(head) + 1e-9)
    for side, sgn in (('L', 1), ('R', -1)):
        want = np.array([-head[1], head[0]]) * sgn
        best = None
        for n in cand[:8]:
            for nb in G.neighbors(n):
                if nb in act1_set:
                    continue
                v = np.array(nodes[nb]) - np.array(nodes[n]); v /= (np.linalg.norm(v) + 1e-9)
                sc = v @ want
                if sc > 0.45 and (best is None or sc > best[0]):
                    best = (sc, n, nb)
        if not best:
            continue
        _, n0, n1 = best
        walk = [n0, n1]
        rr = random.Random(int(frac * 1000) + sgn)
        L = math.dist(nodes[n0], nodes[n1])
        target_len = rr.uniform(170, 300)
        while L < target_len:
            cur, prev = walk[-1], walk[-2]
            vprev = np.array(nodes[cur]) - np.array(nodes[prev]); vprev /= (np.linalg.norm(vprev) + 1e-9)
            opts = []
            for nb in G.neighbors(cur):
                if nb in walk or nb in act1_set:
                    continue
                v = np.array(nodes[nb]) - np.array(nodes[cur]); v /= (np.linalg.norm(v) + 1e-9)
                opts.append((v @ vprev + rr.uniform(-0.6, 0.6), nb))
            if not opts:
                break
            nb = max(opts)[1]
            L += math.dist(nodes[cur], nodes[nb])
            walk.append(nb)
        if L > 60:
            branches.append({'frac': frac, 'side': side, 'path': walk, 'len': L})
print('act1 branches', len(branches))

# ---------------------------------------------------------------- OBJ writer
class Obj:
    def __init__(self):
        self.v, self.vt, self.vn, self.f = [], [], [], []
    def add_vert(self, p, uv, n=(0, 0, 1)):
        self.v.append(p); self.vt.append(uv); self.vn.append(n)
        return len(self.v)
    def quad(self, a, b, c, d):
        self.f.append((a, b, c, d))
    def tri(self, a, b, c):
        self.f.append((a, b, c))
    def save(self, path):
        with open(path, 'w') as f:
            f.write('# RED SHOES geometry\n')
            for p in self.v:
                f.write('v %.4f %.4f %.4f\n' % (p[0] / U, p[1] / U, p[2] / U))
            for t in self.vt:
                f.write('vt %.5f %.5f %.5f\n' % t)
            for n in self.vn:
                f.write('vn %.4f %.4f %.4f\n' % n)
            for fc in self.f:
                f.write('f ' + ' '.join('%d/%d/%d' % (i, i, i) for i in fc) + '\n')
        print('saved', os.path.basename(path), 'verts', len(self.v), 'faces', len(self.f))

def ribbon(obj, pts, width, z, pid, u_vals=None, cap=True):
    pts = np.asarray(pts, float)
    if len(pts) < 2:
        return
    if u_vals is None:
        s = cumlen(pts); u_vals = s / max(s[-1], 1e-9)
    nrm = normals(pts)
    # miter 보정 (최대 2배)
    hw = width / 2.0
    prev = None
    for i, (p, n, u) in enumerate(zip(pts, nrm, u_vals)):
        a = obj.add_vert((p[0] + n[0] * hw, p[1] + n[1] * hw, z), (float(u), 0.0, float(pid)))
        b = obj.add_vert((p[0] - n[0] * hw, p[1] - n[1] * hw, z), (float(u), 1.0, float(pid)))
        if prev:
            obj.quad(prev[0], prev[1], b, a)
        prev = (a, b)

def tri_polygon(obj, poly, z, uv):
    polys = [poly] if poly.geom_type == 'Polygon' else list(getattr(poly, 'geoms', []))
    for pg in polys:
        if pg.is_empty or pg.geom_type != 'Polygon':
            continue
        try:
            tris = shapely.constrained_delaunay_triangles(pg)
        except Exception:
            continue
        for t in tris.geoms:
            c = list(t.exterior.coords)[:3]
            ids = [obj.add_vert((x, y, z), uv) for x, y in c]
            # 반시계 방향 보장
            (x1, y1), (x2, y2), (x3, y3) = c
            if (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1) < 0:
                ids = [ids[0], ids[2], ids[1]]
            obj.tri(*ids)

def in_view(geom, pad=150):
    b = geom.bounds
    return not (b[2] < XMIN - pad or b[0] > XMAX + pad or b[3] < YMIN - pad or b[1] > YMAX + pad)

# ---------------------------------------------------------------- buildings
ob = Obj()
lights = Obj()
for p, h, kind, name in buildings:
    if not in_view(p):
        continue
    p = p.simplify(0.4)
    if p.geom_type != 'Polygon' or p.area < 4:
        continue
    ring = list(p.exterior.coords)
    if not Polygon(ring).exterior.is_ccw:
        ring = ring[::-1]
    hn = h / 100.0
    for (x1, y1), (x2, y2) in zip(ring[:-1], ring[1:]):
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        if L < 0.05:
            continue
        n = (dy / L, -dx / L, 0.0)
        a = ob.add_vert((x1, y1, 0), (0.0, hn, kind), n)
        b = ob.add_vert((x2, y2, 0), (0.0, hn, kind), n)
        c = ob.add_vert((x2, y2, h), (1.0, hn, kind), n)
        d = ob.add_vert((x1, y1, h), (1.0, hn, kind), n)
        ob.quad(a, b, c, d)
    roof = Polygon(ring)
    try:
        tris = shapely.constrained_delaunay_triangles(roof)
        for t in tris.geoms:
            c = list(t.exterior.coords)[:3]
            (x1, y1), (x2, y2), (x3, y3) = c
            if (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1) < 0:
                c = [c[0], c[2], c[1]]
            ids = [ob.add_vert((x, y, h), (1.0, hn, kind), (0, 0, 1)) for x, y in c]
            ob.tri(*ids)
    except Exception:
        pass
    # 3막 도시 불빛: 창문처럼 건물 외곽을 따라 점, 높이별로
    if kind != 1:
        per = roof.exterior.length
        nl = int(min(40, per / 14 * max(1, h / 18)))
        for k in range(nl):
            pt = roof.exterior.interpolate(rnd.uniform(0, per))
            z = rnd.uniform(3, h)
            sz = 1.6
            seed = rnd.random()
            ids = [lights.add_vert((pt.x + dx * sz, pt.y + dy * sz, z), (ci + seed * 0.99, z / 100, 0)) for ci, (dx, dy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1)))]
            lights.quad(*ids)
ob.save(os.path.join(GEO, 'buildings.obj'))

# ---------------------------------------------------------------- ground
og = Obj()
for kind, lst in ((2, palaces), (0, greens), (1, [water_union] if not water_union.is_empty else [])):
    for p in lst:
        if in_view(p):
            tri_polygon(og, p.simplify(0.6), {0: 0.05, 1: 0.08, 2: 0.03}[kind], (0.0, 0.0, float(kind)))
# 바닥판 (격자·지도 바탕) — kind 3
pad = 900
ids = [og.add_vert((x, y, -0.2), (0.0, 0.0, 3.0)) for x, y in ((XMIN - pad, YMIN - pad), (XMAX + pad, YMIN - pad), (XMAX + pad, YMAX + pad), (XMIN - pad, YMAX + pad))]
og.quad(*ids)
og.save(os.path.join(GEO, 'ground.obj'))

# ---------------------------------------------------------------- roads + street lights
orr = Obj()
WID = {0: 2.6, 1: 5.0, 2: 11.0}
for pts, cls, hw in road_lines:
    pts = np.array(pts)
    if not in_view(LineString(pts)):
        continue
    if len(pts) < 2:
        continue
    pts = resample(pts, 6.0)
    ribbon(orr, pts, WID[cls], 0.12 + 0.02 * cls, cls)
    if cls == 2:   # 가로등
        s = cumlen(pts)
        for d in np.arange(12, s[-1], 28):
            i = int(np.searchsorted(s, d)); i = min(i, len(pts) - 1)
            nrm = normals(pts)[i]
            for sg in (1, -1):
                q = pts[i] + nrm * sg * 9
                sz = 1.4
                seed = rnd.random()
                ids = [lights.add_vert((q[0] + dx * sz, q[1] + dy * sz, 6), (ci + seed * 0.99, 0.06, 1)) for ci, (dx, dy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1)))]
                lights.quad(*ids)
orr.save(os.path.join(GEO, 'roads.obj'))
lights.save(os.path.join(GEO, 'lights.obj'))

# ---------------------------------------------------------------- traffic links (실시간 도로 소통)
otr = Obj()
links = []
for i, r in enumerate(city['ROAD_TRAFFIC_STTS']['ROAD_TRAFFIC_STTS']):
    try:
        pts = [proj(*map(float, xy.split('_'))) for xy in r['XYLIST'].split('|') if '_' in xy]
    except Exception:
        continue
    if len(pts) < 2:
        continue
    pts = np.array(pts)
    if not in_view(LineString(pts), pad=0):
        continue
    pts = resample(pts, 4.0)
    idx = len(links)
    s = cumlen(pts)
    ribbon(otr, pts, 6.5, 0.35, idx, u_vals=s / 100.0)   # u = 미터/100 (흐름 애니메이션용)
    links.append({'id': r['LINK_ID'], 'road': r['ROAD_NM'], 'len': round(float(s[-1]), 1)})
otr.save(os.path.join(GEO, 'traffic.obj'))

# ---------------------------------------------------------------- paths (리본)
PATH_IDS = {}
op_ = Obj()
path_meta = []

def add_path(key, pts, width, z, label, kind):
    pid = len(path_meta)
    PATH_IDS[key] = pid
    s = cumlen(pts)
    ribbon(op_, pts, width, z, pid)
    ev = turn_events(pts) if kind != 'branch' else []
    path_meta.append({'id': pid, 'key': key, 'label': label, 'kind': kind, 'len_m': round(float(s[-1]), 1),
                      'turns': ev,
                      'start': [round(float(pts[0][0] / U), 4), round(float(pts[0][1] / U), 4)],
                      'end': [round(float(pts[-1][0] / U), 4), round(float(pts[-1][1] / U), 4)],
                      'bbox': [round(float(pts[:, 0].min() / U), 3), round(float(pts[:, 1].min() / U), 3), round(float(pts[:, 0].max() / U), 3), round(float(pts[:, 1].max() / U), 3)],
                      'samples': [[round(float(x / U), 4), round(float(y / U), 4)] for x, y in resample(pts, max(4.0, s[-1] / 120))]})
    return pid

add_path('act1', act1_pts, 26, 1.0, '최단 경로', 'nav')
add_path('p1_calm', human_trace(routes['p1_calm'], 11), 30, 1.6, '취준생 · 혼잡도 여유', 'persona')
add_path('p1_crowd', human_trace(routes['p1_crowd'], 12), 30, 1.6, '취준생 · 혼잡도 붐빔', 'persona')
add_path('p2_long', human_trace(routes['p2_long'], 21, amp=3.2), 30, 1.8, '대학생 · 쾌적한 날씨', 'persona')
add_path('p2_short', human_trace(routes['p2_short'], 22, amp=3.2), 30, 1.8, '대학생 · 궂은 날씨', 'persona')
add_path('p3_mild', human_trace(routes['p3_mild'], 31, amp=1.6), 30, 2.0, '신입사원 · 소통 원활', 'persona')
add_path('p3_strong', human_trace(routes['p3_strong'], 32, amp=1.6), 30, 2.0, '신입사원 · 정체 우회', 'persona')
for i, b in enumerate(branches):
    pts = human_trace([*b['path']], 100 + i, amp=1.2, back_offset=0)
    pid = add_path('br%d' % i, pts, 22, 1.3, '이탈 %s' % b['side'], 'branch')
    path_meta[pid]['frac'] = b['frac']; path_meta[pid]['side'] = b['side']
op_.save(os.path.join(GEO, 'paths.obj'))

meta = {
    'units': '1.0 = 100 m, x=east y=north z=up',
    'origin_lonlat': [LON0, LAT0],
    'view_m': [XMIN, XMAX, YMIN, YMAX],
    'start': {'name': '경복궁역', 'xy': [round(nodes[A][0] / U, 4), round(nodes[A][1] / U, 4)]},
    'end': {'name': '시청역', 'xy': [round(nodes[B][0] / U, 4), round(nodes[B][1] / U, 4)]},
    'paths': path_meta,
    'traffic_links': links,
    'landmarks': {k: [round(v[0] / U, 4), round(v[1] / U, 4)] for k, v in {
        '광화문': proj(126.97690, 37.57590), '세종대왕상': proj(126.97690, 37.57260), '청계광장': proj(126.97850, 37.56920),
        '서울광장': proj(126.97800, 37.56650), '대한문': proj(126.97680, 37.56570), '정동길': proj(126.97150, 37.56630),
        '경복궁역': nodes[A], '시청역': nodes[B]}.items()},
}
json.dump(meta, open(os.path.join(DATA, 'routes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('paths', [(m['key'], m['len_m'], len(m['turns'])) for m in path_meta])
