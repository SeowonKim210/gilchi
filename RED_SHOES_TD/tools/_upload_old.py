# Install the official Arduino AVR core 1.8.5 (bundles avrdude 6.3) and upload red_shoes.ino.
# Run inside the TouchDesigner textport:
#   exec(open(r'C:/Users/sw321/Desktop/RED_SHOES_TD/tools/_upload_old.py',encoding='utf-8').read())
import subprocess, os, threading, time, glob

_HOME = os.path.expanduser('~')
_CLI = _HOME + r'/AppData/Local/Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe'
_ROOT = r'C:/Users/sw321/Desktop/RED_SHOES_TD'
_SK = _ROOT + '/arduino/red_shoes'
_OUT = _ROOT + '/tools/arduino_old_log.txt'
_BUILD = _ROOT + '/tools/_build'

def _run(args, t=600):
    r = subprocess.run(args, capture_output=True, timeout=t, creationflags=0x08000000)
    return r.returncode, (r.stdout + r.stderr).decode('utf-8', 'ignore')

def _job():
    log = []
    def w(*a):
        log.append(' '.join(str(x) for x in a))
        open(_OUT, 'w', encoding='utf-8').write('\n'.join(log) + '\n')
    try:
        w('START', time.strftime('%H:%M:%S'))
        rc, o = _run([_CLI, 'core', 'update-index'], 300); w('update-index', rc)
        rc, o = _run([_CLI, 'core', 'install', 'arduino:avr@1.8.5'], 900); w('install', rc, o[-600:])
        rc, o = _run([_CLI, 'compile', '--fqbn', 'arduino:avr:uno', '--output-dir', _BUILD, _SK], 600)
        w('compile', rc, o[-400:])
        hexf = _BUILD + '/red_shoes.ino.hex'
        cands = glob.glob(_HOME + r'/AppData/Local/Arduino15/packages/arduino/tools/avrdude/6.3*/bin/avrdude.exe')
        w('avrdude6', cands)
        if not cands or not os.path.exists(hexf):
            w('MISSING avrdude 6.3 or hex'); return
        ad = cands[0]
        conf = os.path.dirname(os.path.dirname(ad)) + '/etc/avrdude.conf'
        ok = False
        for i in range(4):
            for baud in ('115200', '57600'):
                rc, o = _run([ad, '-C' + conf, '-v', '-patmega328p', '-carduino', '-PCOM3',
                              '-b' + baud, '-D', '-Uflash:w:' + hexf + ':i'], 120)
                tail = [l for l in o.splitlines() if ('rror' in l or 'written' in l or 'verified' in l
                        or 'signature' in l or 'not in sync' in l or 'Writing' in l)]
                w('try', i, baud, 'rc', rc, ' | '.join(tail[-8:]))
                if rc == 0:
                    ok = True; break
            if ok: break
            time.sleep(2)
        w('UPLOAD OK' if ok else 'UPLOAD FAILED', time.strftime('%H:%M:%S'))
    except Exception as e:
        w('EXC', repr(e))

threading.Thread(target=_job, daemon=True).start()
print('old-avrdude upload started; log ->', _OUT)
