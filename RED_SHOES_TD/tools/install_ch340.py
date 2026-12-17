# CH340 USB 드라이버 3.7.2022.01 설치 (Arduino 공식 안내: support.arduino.cc 13148652511260)
# 최신 드라이버(3.8+)에서 일부 CH340 보드가 "can't set com-state" 로 업로드가 안 되는 문제 해결용
import os, subprocess, urllib.request

ROOT = r'C:/Users/sw321/Desktop/RED_SHOES_TD'
URL = 'https://web.archive.org/web/20220519153932id_/https://www.wch-ic.com/downloads/file/65.html'
DST = ROOT + '/tools/CH341SER_3.7.2022.01.exe'

req = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'})
data = urllib.request.urlopen(req, timeout=60).read()
print('downloaded', len(data), 'bytes, header', data[:2])
if data[:2] != b'MZ':
    raise SystemExit('not an executable — stop')
open(DST, 'wb').write(data)

ps = ('$s = Get-AuthenticodeSignature "%s"; "STATUS=" + $s.Status; "SIGNER=" + $s.SignerCertificate.Subject' % DST.replace('/', '\\'))
r = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, timeout=60)
out = r.stdout.decode('cp949', 'ignore')
print(out.strip())
SIGNED_OK = ('STATUS=Valid' in out) and (('WCH' in out.upper()) or ('QINHENG' in out.upper()))
print('SIGNED_OK', SIGNED_OK)
