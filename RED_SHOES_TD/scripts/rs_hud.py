"""
RED SHOES · HUD 레이아웃 (1280×720 기준 픽셀)
TouchDesigner Text TOP과 미리보기 렌더러가 같은 표를 씁니다.
(x, y) = 기준점, y는 위에서부터. align: left / center / right. valign: center
"""
W, H = 1280, 720

# id: (x, y, 크기px, 굵기, 정렬, (r,g,b))
LAYOUT = {
    'ticker':     (40, 690, 13, 'Medium', 'left', (0.80, 0.86, 0.92)),
    'act':        (40, 38, 14, 'SemiBold', 'left', (0.86, 0.90, 0.95)),
    'title':      (640, 318, 92, 'StoryBold', 'center', (0.97, 0.95, 0.93)),
    'subtitle':   (640, 392, 22, 'CJK', 'center', (0.92, 0.82, 0.62)),
    'prompt':     (640, 590, 22, 'Story', 'center', (0.96, 0.93, 0.86)),
    'nav':        (640, 40, 17, 'SemiBold', 'center', (0.78, 0.92, 1.00)),
    'alert':      (640, 300, 54, 'Bold', 'center', (1.00, 0.36, 0.32)),
    'alert_sub':  (640, 360, 18, 'SemiBold', 'center', (1.00, 0.72, 0.70)),
    'noreroute':  (640, 330, 44, 'Bold', 'center', (1.00, 0.86, 0.55)),
    'p_no':       (72, 470, 64, 'Bold', 'left', (1.00, 0.80, 0.34)),
    'p_name':     (72, 530, 28, 'Bold', 'left', (0.98, 0.96, 0.92)),
    'p_crit':     (72, 566, 18, 'Medium', 'left', (0.98, 0.86, 0.62)),
    'p_data':     (72, 604, 16, 'SemiBold', 'left', (0.70, 0.92, 1.00)),
    'p_rule':     (72, 630, 16, 'Medium', 'left', (0.95, 0.95, 0.95)),
    'p_quote':    (1208, 640, 20, 'Medium', 'right', (0.98, 0.94, 0.86)),
    'p_dist':     (1208, 40, 15, 'SemiBold', 'right', (1.00, 0.85, 0.50)),
    'line1':      (640, 316, 44, 'StoryBold', 'center', (0.98, 0.95, 0.88)),
    'line2':      (640, 380, 44, 'StoryBold', 'center', (1.00, 0.82, 0.40)),
    'credit':     (640, 600, 15, 'Medium', 'center', (0.82, 0.82, 0.86)),
    'osm':        (1240, 690, 12, 'Story', 'right', (0.70, 0.72, 0.74)),
}

ORDER = ['ticker', 'osm', 'act', 'nav', 'p_dist', 'p_no', 'p_name', 'p_crit', 'p_data', 'p_rule', 'p_quote',
         'alert', 'alert_sub', 'noreroute', 'title', 'subtitle', 'prompt', 'line1', 'line2', 'credit']

# 페르소나 초상 이미지 위치 (x, y, w, h) — 카드 왼쪽 위
PORTRAIT = (72, 262, 168, 196)   # images/persona_card_N.png 에 이미 이 위치로 배치됨

# 한자(致)가 들어가는 글자는 CJK 폰트: TouchDesigner는 Windows 기본 '맑은 고딕'
CJK_FONT_TD = 'Malgun Gothic'

# 동화풍 글꼴: 고운바탕 (Google Fonts, SIL OFL) — fonts/GowunBatang-*.ttf
FONT_FILES = {'Story': 'fonts/GowunBatang-Regular.ttf', 'StoryBold': 'fonts/GowunBatang-Bold.ttf'}
SCRIM = True
