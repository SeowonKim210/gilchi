# RED SHOES · 아두이노 스케치 컴파일/업로드 (Arduino IDE에 들어 있는 arduino-cli 사용)
# TouchDesigner Textport:  exec(open(r'<폴더>/tools/arduino_upload.py', encoding='utf-8').read())
# 결과는 tools/arduino_log.txt 에 기록되고, 업로드가 끝나면 RED_SHOES의 아두이노 포트/연결이 자동 설정됩니다.
import os, json, subprocess, threading, time

ROOT = r'C:/Users/sw321/Desktop/RED_SHOES_TD'
CLI = os.path.expanduser('~') + r'/AppData/Local/Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe'
SKETCH = ROOT + '/arduino/red_shoes'
FQBN = 'arduino:avr:uno'
LOG = ROOT + '/tools/arduino_log.txt'
NOWIN = 0x08000000  # CREATE_NO_WINDOW


def _run(args, log):
    log.write('\n$ ' + ' '.join(args[1:]) + '\n'); log.flush()
    r = subprocess.run(args, capture_output=True, timeout=240, creationflags=NOWIN)
    out = (r.stdout + r.stderr).decode('utf-8', 'ignore')
    log.write(out + '\n[exit %d]\n' % r.returncode); log.flush()
    return r.returncode, out


def detect_port(log):
    code, out = _run([CLI, 'board', 'list', '--format', 'json'], log)
    try:
        js = json.loads(out[out.index('{'):] if '{' in out else out[out.index('['):])
    except Exception:
        return None
    items = js.get('detected_ports', js) if isinstance(js, dict) else js
    best = None
    for it in items:
        p = it.get('port', it)
        addr = p.get('address', '')
        label = (p.get('label', '') + ' ' + json.dumps(p.get('properties', {}))).lower()
        if not addr.upper().startswith('COM') or addr.upper() == 'COM1':
            continue
        score = 1 + (2 if it.get('matching_boards') else 0) + (2 if ('ch340' in label or '1a86' in label or '2341' in label or 'arduino' in label) else 0)
        if best is None or score > best[0]:
            best = (score, addr)
    return best[1] if best else None


import builtins
BOX = builtins.__dict__.setdefault('_RED_SHOES_ARDUINO', {})   # rs_td.tick()가 메인 스레드에서 적용


def job(upload=True):
    with open(LOG, 'w', encoding='utf-8') as log:
        log.write(time.strftime('%H:%M:%S') + ' RED SHOES arduino\n')
        code, _ = _run([CLI, 'compile', '--fqbn', FQBN, SKETCH], log)
        if code != 0:
            log.write('COMPILE FAILED\n'); return
        log.write('COMPILE OK\n')
        if not upload:
            return
        port = None
        for _ in range(60):                 # USB가 꽂힐 때까지 최대 3분 기다림
            port = detect_port(log)
            if port:
                break
            time.sleep(3)
        if not port:
            log.write('NO BOARD: 아두이노 USB 연결을 확인하세요\n'); return
        log.write('PORT ' + port + '\n'); log.flush()
        # 업로드 중에는 TouchDesigner 시리얼을 닫아야 함
        BOX['disconnect'] = True
        time.sleep(1.5)
        code = 1
        # Uno 정품 부트로더 → 실패하면 구형 부트로더(복제 보드에 흔함)로 다시
        for fq in (FQBN,) * 6:   # 이 보드는 Uno(115200) 부트로더 — 연결이 불안정하면 여러 번 시도
            code, _ = _run([CLI, 'compile', '--upload', '-p', port, '--fqbn', fq, SKETCH], log)
            if code == 0:
                log.write('UPLOADED WITH ' + fq + '\n')
                break
            time.sleep(1.0)
        if code != 0:
            log.write('UPLOAD FAILED\n'); return
        log.write('UPLOAD OK\n'); log.flush()
        time.sleep(2.5)   # 부팅 신호(왼발→오른발→LED) 기다림
        BOX['connect'] = port
        log.write('CONNECTED ' + port + '\n')


UPLOAD = globals().get('UPLOAD', True)
threading.Thread(target=job, args=(UPLOAD,), daemon=True).start()
print('arduino job started (log: tools/arduino_log.txt)')
