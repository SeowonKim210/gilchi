# RED SHOES · 내비게이션 안내 음성 만들기 (Windows 기본 한국어 음성, PowerShell System.Speech)
# TouchDesigner Textport 또는 일반 Python에서 실행. 결과: audio/v_*.wav
import subprocess, os
ROOT = r'C:/Users/sw321/Desktop/RED_SHOES_TD'
LINES = {
    'v_start': '경로 안내를 시작합니다. 경복궁역에서 시청역까지, 최단 경로입니다.',
    'v_deviate': '경로를 이탈했습니다.',
    'v_noreroute': '재탐색하지 않습니다.',
    'v_arrive': '목적지에 도착했습니다.',
}
ps = ['Add-Type -AssemblyName System.Speech',
      '$s = New-Object System.Speech.Synthesis.SpeechSynthesizer',
      '$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -eq "ko-KR" } | Select-Object -First 1',
      'if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }',
      '$s.Rate = -1',
      'Write-Output ("voice: " + $s.Voice.Name)']
for k, t in LINES.items():
    out = (ROOT + '/audio/' + k + '.wav').replace('/', '\\')
    ps += ['$s.SetOutputToWaveFile("%s")' % out, '$s.Speak("%s")' % t]
ps += ['$s.SetOutputToNull()', '$s.Dispose()']
r = subprocess.run(['powershell', '-NoProfile', '-Command', '; '.join(ps)], capture_output=True, text=True, timeout=60)
print(r.stdout.strip(), r.stderr.strip()[:300])
for k in LINES:
    p = ROOT + '/audio/' + k + '.wav'
    print(k, os.path.getsize(p) if os.path.exists(p) else 'missing')
