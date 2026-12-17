# Figma에서 생성한 페르소나 원본 이미지 내려받기 (URL 7일 유효)
import urllib.request, os
dst = r'C:/Users/sw321/Desktop/RED_SHOES_TD/images/raw'
os.makedirs(dst, exist_ok=True)
urls = ['969d51aa-314a-4f0c-afed-d8357eae69bd', 'd14aacaf-6372-4661-b294-bc0c392881a5', '1f695cce-def5-49a3-b89b-ee7591bbe5b2']
for i, u in enumerate(urls):
    req = urllib.request.Request('https://www.figma.com/api/mcp/asset/%s.png' % u, headers={'User-Agent': 'Mozilla/5.0'})
    data = urllib.request.urlopen(req, timeout=60).read()
    open(dst + '/persona_%d_raw.png' % (i + 1), 'wb').write(data)
    print('saved', i + 1, len(data))
