# Dev runner (Execute DAT): tools/cmd.py 파일이 바뀌면 실행하고 결과를 tools/cmd_out.txt에 남깁니다.
# 개발용 — 전시 때는 Active 끄기
import os, io, sys, traceback, time

CMD = r'C:/Users/sw321/Desktop/RED_SHOES_TD/tools/cmd.py'
OUT = CMD[:-3] + '_out.txt'

def onFrameStart(frame):
    if frame % 20:
        return
    try:
        m = os.path.getmtime(CMD)
    except Exception:
        return
    if me.fetch('cmd_mtime', 0) == m:
        return
    me.store('cmd_mtime', m)
    buf = io.StringIO()
    old = sys.stdout
    sys.stdout = buf
    t0 = time.time()
    try:
        src = open(CMD, encoding='utf-8').read()
        import td
        g = dict(vars(td))
        g.update({'__name__': '__cmd__', '__file__': CMD, 'me': me})
        exec(compile(src, CMD, 'exec'), g)
        status = 'OK'
    except Exception:
        traceback.print_exc(file=buf)
        status = 'ERROR'
    finally:
        sys.stdout = old
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('%s %.2fs @%s\n%s' % (status, time.time() - t0, time.strftime('%H:%M:%S'), buf.getvalue()))
    return
