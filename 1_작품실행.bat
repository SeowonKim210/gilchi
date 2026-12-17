@echo off
chcp 65001 >nul
title RED SHOES - 작품 실행
cd /d "%~dp0"
set "TOE=%~dp0RED_SHOES_TD\RED_SHOES_TD_v5.toe"
set "TDEXE="
for /d %%D in ("%ProgramFiles%\Derivative\TouchDesigner*") do if exist "%%D\bin\TouchDesigner.exe" set "TDEXE=%%D\bin\TouchDesigner.exe"
if not defined TDEXE (
  echo.
  echo  [!] TouchDesigner 가 설치되어 있지 않습니다.
  echo      https://derivative.ca/download 에서 TouchDesigner 2025 버전을 설치한 뒤 다시 실행해 주세요.
  echo      ^(무료 Non-Commercial 라이선스로 실행 가능^)
  start "" "https://derivative.ca/download"
  pause
  exit /b
)
echo.
echo  RED SHOES 를 여는 중입니다...
echo.
echo  [조작]  w : 전체화면    Esc : 전체화면 닫기    space : 사람 있음(시뮬레이션)
echo          a / d (누르고 있기) : 왼발 / 오른발 이탈    n : 다음 막    i : 처음(대기)
echo          b : 웹캠 배경 다시 찍기 ^(발판 위에 아무도 없을 때^)    g : 디버그 화면
echo.
echo  아두이노(신발)는 USB 로 먼저 꽂아 두세요. 포트가 COM4 가 아니면
echo  TouchDesigner 에서 /project1/RED_SHOES 의 Serial Port 를 바꿔 주세요.
start "" "%TDEXE%" "%TOE%"
timeout /t 8 >nul
