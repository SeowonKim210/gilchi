@echo off
chcp 65001 >nul
title RED SHOES - 아두이노(신발) 펌웨어 업로드
cd /d "%~dp0"
set "CLI="
for %%P in ("%ProgramFiles%\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe" "%LocalAppData%\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe") do if exist %%P set "CLI=%%~P"
if not defined CLI (
  echo  [!] Arduino IDE 2.x 가 필요합니다. https://www.arduino.cc/en/software 에서 설치해 주세요.
  echo      ^(호환보드 CH340 칩이면 CH340 드라이버도 설치^)
  pause
  exit /b
)
echo  연결된 보드 목록:
"%CLI%" board list
echo.
set /p PORT= 신발 아두이노가 연결된 포트를 입력하세요 (예: COM4) :
"%CLI%" core install arduino:avr
"%CLI%" compile --upload -p %PORT% --fqbn arduino:avr:uno "%~dp0RED_SHOES_TD\arduino\red_shoes"
if errorlevel 1 (
  echo.
  echo  [!] 업로드 실패. TouchDesigner 가 포트를 쓰고 있으면 먼저 닫고, 다른 USB 포트(본체 뒤)에 꽂아 다시 시도하세요.
) else (
  echo.
  echo  업로드 완료! 1_작품실행.bat 으로 작품을 여세요.
)
pause
