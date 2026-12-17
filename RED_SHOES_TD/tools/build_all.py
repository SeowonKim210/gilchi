# RED SHOES · 한 번에 전부 만들기 (TouchDesigner Textport 에 한 줄 붙여넣기)
#   exec(open(r'C:/Users/sw321/Desktop/RED_SHOES_TD/tools/build_all.py',encoding='utf-8').read())
# 1) 기본 네트워크  2) 포인트 클라우드 도시  3) 이동 동선 잔상  4) 저장 → RED_SHOES_TD_v5.toe
ROOT = r'C:/Users/sw321/Desktop/RED_SHOES_TD'
exec(open(ROOT + '/tools/build_td.py', encoding='utf-8').read())
B = op('/project1/RED_SHOES')
for f in B.findChildren(type=fileinSOP):
    f.lock = False
    try:
        f.par.reloadpulse.pulse()
    except Exception:
        pass
    f.cook(force=True)
    f.lock = True
print('geo', [(f.parent().name, f.numPoints) for f in B.findChildren(type=fileinSOP)])
exec(open(ROOT + '/tools/td_pointcloud.py', encoding='utf-8').read())
exec(open(ROOT + '/tools/td_feedback.py', encoding='utf-8').read())
B.par.Serialport = 'COM4'
B.par.Serialactive = False      # 아두이노를 연결하면 True 로 (또는 RED_SHOES 파라미터 '시리얼 사용' 켜기)
project.save(ROOT + '/RED_SHOES_TD_v5.toe')
print('BUILD ALL OK ->', project.name)
