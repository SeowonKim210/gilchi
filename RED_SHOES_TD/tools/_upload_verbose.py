# 업로드 진단용 (자세한 avrdude 로그) → tools/arduino_verbose.txt
import os, subprocess, threading
CLI = os.path.expanduser('~') + r'/AppData/Local/Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe'
SK = r'C:/Users/sw321/Desktop/RED_SHOES_TD/arduino/red_shoes'
OUT = r'C:/Users/sw321/Desktop/RED_SHOES_TD/tools/arduino_verbose.txt'

def go():
    r = subprocess.run([CLI, 'upload', '-v', '-p', 'COM3', '--fqbn', 'arduino:avr:uno', SK], capture_output=True, timeout=120, creationflags=0x08000000)
    open(OUT, 'w', encoding='utf-8').write((r.stdout + r.stderr).decode('utf-8', 'ignore') + '\n[exit %d]\n' % r.returncode)

threading.Thread(target=go, daemon=True).start()
print('verbose upload started')
