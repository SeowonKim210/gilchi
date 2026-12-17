"""
RED SHOES · 포인트 클라우드 생성 (라이다 스캔 미학)
geo/*.obj (OSM 기반 광화문·덕수궁 메시) → data/pointcloud.npy
  1280 × 1024 float32 RGBA = 점 1,310,720개
  rgb = 월드 위치 (1.0 = 100 m, x 동 · y 북 · z 위), a = 종류 + 0.999 × 개별 밝기
  종류: 0 일반 벽 · 1 궁궐/문화재 벽 · 2 랜드마크 벽 · 3 지붕 · 4 궁궐 지붕 · 5 윤곽선
        6 도로(간선) · 7 골목·보행로 · 8 바닥 · 9 공원 · 10 물 · 11 궁궐 마당   (-1 = 빈 칸)
라이다처럼 벽은 일정 간격의 수평 스캔 줄무늬로, 바닥은 스캐너에서 멀수록 성기게 뿌립니다.
"""
import os, numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, 'geo')
W, H = 1280, 1024
N = W * H
rng = np.random.default_rng(20261128)


def load(name):
    v, vt, vn, f = [], [], [], []
    for line in open(os.path.join(GEO, name)):
        c = line[:2]
        if c == 'v ':
            v.append(line[2:])
        elif c == 'vt':
            vt.append(line[3:])
        elif c == 'vn':
            vn.append(line[3:])
        elif c == 'f ':
            f.append([int(x.split('/')[0]) - 1 for x in line[2:].split()])
    V = np.loadtxt(v, dtype='f8'); T = np.loadtxt(vt, dtype='f8'); Nn = np.loadtxt(vn, dtype='f8')
    tri = []
    for fc in f:
        for i in range(1, len(fc) - 1):
            tri.append((fc[0], fc[i], fc[i + 1]))
    return V, T, Nn, np.array(tri, dtype='i8')


def sample(V, tri, n, weights=None):
    """삼각형 면적 비례 균일 샘플 → (점, 삼각형 인덱스)"""
    a, b, c = V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    w = area if weights is None else area * weights
    p = w / w.sum()
    k = rng.choice(len(tri), size=n, p=p)
    r1 = np.sqrt(rng.random(n)); r2 = rng.random(n)
    pts = a[k] * (1 - r1)[:, None] + b[k] * (r1 * (1 - r2))[:, None] + c[k] * (r1 * r2)[:, None]
    return pts, k


chunks = []   # (xyz, attr)

def add(pts, kind, inten):
    chunks.append((pts.astype('f4'), (kind + 0.999 * np.clip(inten, 0, 1)).astype('f4')))

# ---------------------------------------------------------------- 건물
V, T, Nn, tri = load('buildings.obj')
nz = Nn[tri[:, 0], 2]
kindb = np.round(T[tri[:, 0], 2]).astype(int)
wall = np.abs(nz) < 0.5
roof = ~wall

# 벽: 수평 스캔 줄무늬 (0.8 m 간격) — 줄 위에서만 점이 생기도록 z 를 양자화
nw = 560_000
pw, kw = sample(V, tri[wall], nw)
dz = 0.008
z = pw[:, 2]
zq = np.round(z / dz) * dz + rng.normal(0, 0.0006, nw)
top = V[tri[wall][kw]][:, :, 2].max(axis=1)
pw[:, 2] = np.clip(zq, 0.0, top)
hfrac = pw[:, 2] / np.maximum(top, 1e-3)
kw_kind = kindb[wall][kw]
kind_wall = np.where(kw_kind == 1, 1, np.where(kw_kind == 2, 2, 0))
# 밝기: 위로 갈수록 조금 밝게 + 스캔 노이즈
inten = 0.35 + 0.45 * hfrac + rng.normal(0, 0.12, nw)
for kv in (0, 1, 2):
    m = kind_wall == kv
    add(pw[m], kv, inten[m])

# 윤곽선: 벽 윗변을 따라 촘촘히 (실루엣이 또렷한 스캔)
ne = 110_000
pe, ke = sample(V, tri[wall], ne)
pe[:, 2] = V[tri[wall][ke]][:, :, 2].max(axis=1)
add(pe, 5, 0.6 + 0.4 * rng.random(ne))

# 지붕
nr = 150_000
pr, kr = sample(V, tri[roof], nr)
kr_kind = kindb[roof][kr]
inten = 0.45 + 0.35 * rng.random(nr)
m = kr_kind == 1
add(pr[~m], 3, inten[~m])
add(pr[m], 4, inten[m])

# ---------------------------------------------------------------- 도로
V, T, Nn, tri = load('roads.obj')
rk = np.round(T[tri[:, 0], 2]).astype(int)
wts = np.where(rk == 2, 1.4, 1.0)
nrd = 200_000
pr, kr = sample(V, tri, nrd, wts)
pr[:, 2] = np.maximum(pr[:, 2], 0.0005)
kind = np.where(rk[kr] == 2, 6, 7)
across = T[tri[kr, 0], 1]  # 리본 폭 방향 좌표 (가장자리 밝게 하려는 근사)
inten = 0.4 + 0.4 * rng.random(nrd)
for kv in (6, 7):
    mm = kind == kv
    add(pr[mm], kv, inten[mm])

# ---------------------------------------------------------------- 공원 · 물 · 궁궐 마당
V, T, Nn, tri = load('ground.obj')
gk = np.round(T[tri[:, 0], 2]).astype(int)
for src, dst, n in ((0, 9, 70_000), (1, 10, 25_000), (2, 11, 60_000)):
    sel = tri[gk == src]
    if len(sel) == 0:
        continue
    p, _ = sample(V, sel, n)
    if dst == 9:   # 공원: 나무처럼 군데군데 뭉친 높이
        p[:, 2] += np.abs(rng.normal(0, 0.03, n)) * (rng.random(n) < 0.55)
    add(p, dst, 0.3 + 0.5 * rng.random(n))

# ---------------------------------------------------------------- 바닥 (스캐너 중심에서 멀수록 성기게)
used = sum(len(c[0]) for c in chunks)
nf = N - used
if nf > 0:
    r = np.sqrt(rng.random(nf)) ** 1.6 * 13.0
    th = rng.random(nf) * 2 * np.pi
    p = np.stack([np.cos(th) * r, np.sin(th) * r * 1.05, np.zeros(nf)], 1)
    # 라이다 바닥 링 (스캐너 주위 동심원 패턴)
    ring = rng.random(nf) < 0.35
    rr = np.round(r[ring] / 0.12) * 0.12
    p[ring, 0] = np.cos(th[ring]) * rr; p[ring, 1] = np.sin(th[ring]) * rr * 1.05
    add(p, 8, 0.15 + 0.35 * rng.random(nf))

xyz = np.concatenate([c[0] for c in chunks])[:N]
att = np.concatenate([c[1] for c in chunks])[:N]
order = rng.permutation(len(xyz))   # 섞어 두면 줄여 그릴 때도 고르게 남음
xyz, att = xyz[order], att[order]
out = np.zeros((N, 4), 'f4'); out[:, 3] = -1.0
out[:len(xyz), :3] = xyz; out[:len(xyz), 3] = att
out = out.reshape(H, W, 4)
np.save(os.path.join(ROOT, 'data', 'pointcloud.npy'), out)
cnt = {k: int(((att >= k) & (att < k + 1)).sum()) for k in range(12)}
print('points', len(xyz), cnt)
