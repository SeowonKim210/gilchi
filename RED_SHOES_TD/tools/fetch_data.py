# RED SHOES - 데이터 수집 스크립트 (TouchDesigner Textport 또는 일반 Python에서 실행)
# 광화문·덕수궁 일대 OpenStreetMap 보행망/건물/공원/물길 + 서울 실시간 도시데이터 샘플 저장
import json, os, urllib.request, urllib.parse, ssl, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if '__file__' in globals() else r'C:/Users/sw321/Desktop/RED_SHOES_TD'
DATA = os.path.join(ROOT, 'data')
os.makedirs(DATA, exist_ok=True)

# 광화문광장 ~ 시청 ~ 덕수궁 ~ 청계천 시작점 (south, west, north, east)
BBOX = (37.5600, 126.9665, 37.5790, 126.9870)

QUERY = """
[out:json][timeout:90];
(
  way["highway"]({s},{w},{n},{e});
  way["building"]({s},{w},{n},{e});
  way["leisure"~"park|garden"]({s},{w},{n},{e});
  way["landuse"~"grass|recreation_ground"]({s},{w},{n},{e});
  way["historic"]({s},{w},{n},{e});
  way["waterway"]({s},{w},{n},{e});
  way["natural"="water"]({s},{w},{n},{e});
  node["highway"="elevator"]({s},{w},{n},{e});
  node["railway"="subway_entrance"]({s},{w},{n},{e});
);
out body;
>;
out skel qt;
""".format(s=BBOX[0], w=BBOX[1], n=BBOX[2], e=BBOX[3])

ENDPOINTS = [
    'https://overpass-api.de/api/interpreter',
    'https://overpass.kumi.systems/api/interpreter',
    'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
]

def fetch_osm():
    body = urllib.parse.urlencode({'data': QUERY}).encode()
    last = None
    for ep in ENDPOINTS:
        try:
            req = urllib.request.Request(ep, data=body, headers={'User-Agent': 'RED-SHOES-student-project/1.0'})
            with urllib.request.urlopen(req, timeout=120) as r:
                raw = r.read()
            js = json.loads(raw)
            path = os.path.join(DATA, 'osm_gwanghwamun.json')
            with open(path, 'wb') as f:
                f.write(raw)
            return 'OSM OK %s elements=%d bytes=%d' % (ep, len(js.get('elements', [])), len(raw))
        except Exception as ex:
            last = ex
            time.sleep(1)
    return 'OSM FAIL %r' % (last,)

def fetch_citydata(key='sample'):
    area = urllib.parse.quote('광화문·덕수궁')
    url = 'http://openapi.seoul.go.kr:8088/%s/json/citydata/1/5/%s' % (key, area)
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            raw = r.read()
        with open(os.path.join(DATA, 'citydata_sample.json'), 'wb') as f:
            f.write(raw)
        return 'CITY OK bytes=%d head=%s' % (len(raw), raw[:160].decode('utf-8', 'ignore'))
    except Exception as ex:
        return 'CITY FAIL %r' % (ex,)

print(fetch_osm())
print(fetch_citydata())
