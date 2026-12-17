# RED SHOES · 길致

신발을 신으면 켜지는 3D 지도로 '최적'의 기준을 되묻는 인터랙티브 설치 (김서원, 중앙대 실감미디어 졸업작품 2026)

## 바로 실행
1. `RED_SHOES.2.toe` (번호가 가장 큰 .toe)를 TouchDesigner 2025로 엽니다.
2. 웹캠 없이 시연: TouchDesigner 창 클릭 → `Space`(관객 있음) → `A`/`D`로 이탈 3번 → 2막·3막 자동 진행.
3. 출력 창: `W` (닫기 Esc). 디버그: `G`. 빈 바닥 다시 찍기: `B`. 다음 막: `N`. 대기: `I`.
4. 설정은 `RED_SHOES` 노드 → 파라미터 창 **RED SHOES** 페이지 (아두이노 포트·연결, 웹캠, 민감도, 인증키, 음량, 출력 모니터).

## 아두이노
`arduino/red_shoes/red_shoes.ino` 업로드 (업로드 동안 TouchDesigner의 '아두이노 연결'은 끄기).
D9 왼발 IRF520 SIG · D10 오른발 IRF520 SIG · D6 → 220Ω → 빨간 LED.

## 폴더
- `scripts/` 쇼 로직(rs_core.py), TouchDesigner 연결(rs_td.py), HUD 배치(rs_hud.py)
- `shaders/` GLSL 셰이더 · `geo/` 3D 도시 OBJ · `data/` 경로·도시데이터 · `images/` 페르소나 카드
- `audio/` BGM(임시 합성음 — Suno 주제곡으로 같은 이름 교체)·효과음·안내 음성
- `tools/` 다시 만들기용 스크립트
  - `fetch_data.py` OSM·도시데이터 다시 받기 → `build_geometry.py` 지도·경로 다시 계산(Python 3 + networkx, shapely)
  - `build_td.py` TouchDesigner 네트워크 다시 만들기 (Textport에서 exec)
  - `make_voice.py` 안내 음성 다시 만들기 · `make_audio.py` 임시 BGM · `preview.py` 오프라인 미리보기
  - `_probe*`, `_bisect.py`, `_snap_states.py`, `snap/`, `runner_dat.py`, `cmd.py` 는 개발 중 점검용 (지워도 됨)

## 출처
지도 © OpenStreetMap contributors (ODbL) · 실시간 데이터 서울특별시 열린데이터광장 (공공누리 1유형) ·
페르소나 초상 AI 생성(Figma · Gemini 3.1 Flash Image) · 폰트 Pretendard (OFL) · 안내 음성 Windows TTS
