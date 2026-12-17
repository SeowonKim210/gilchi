/*
  RED SHOES — 양발 진동 + 구두 LED (Arduino Uno R3 / IRF520 MOSFET ×2 / 3V 코인 진동모터 ×2)
  TouchDesigner(Serial DAT, 9600bps)에서 한 글자 명령을 받습니다.

  배선 (기획서 회로도와 동일)
    D9  → 왼발  IRF520 SIG        D10 → 오른발 IRF520 SIG
    D6  → 220Ω → 빨간 LED(+)      5V  → 각 IRF520 VIN, GND 공통

  명령
    L / R   1막 이탈 경고: 그쪽 발 짧게 3번 (강)
    B       재탐색하지 않습니다: 양발 길게 1번
    l / r   2막 갈림길: 그쪽 발 부드럽게 1번
    1       취준생 리듬: 가볍고 불규칙
    2       대학생 리듬: 느리고 고른 발걸음 (왼·오 번갈아)
    3       신입사원 리듬: 길고 일정
    4       3막: 진동이 점점 잦아듦
    S       진동 모두 멈춤
    a ~ j   구두 LED 밝기 (a 꺼짐 … j 최대, 부드럽게 변함)

  안전: 3V 모터 보호를 위해 PWM 최대 220으로 제한
*/

const int PIN_L = 9;
const int PIN_R = 10;
const int PIN_LED = 6;
const int PWM_MAX = 220;

// 한쪽 신발만 있을 때 true: 오른발 신호도 D9 한 짝으로 보내되, 패턴으로 구분
//   왼쪽 경고 L = 짧게 3번 / 오른쪽 경고 R = 길게 1번
//   왼쪽 갈림길 l = 톡 1번 / 오른쪽 갈림길 r = 톡톡 2번
const bool ONE_SHOE = false;   // 양쪽 신발 연결 (D9 왼발, D10 오른발). 한 짝만 쓸 땐 true

enum Rhythm { R_NONE, R_ANXIOUS, R_STROLL, R_STEADY, R_FADE };
Rhythm rhythm = R_NONE;
unsigned long rhythmT0 = 0;
unsigned long nextEvent = 0;
bool anxOn = false;

// 발마다 '지금 울리는 펄스'
struct Pulse {
  unsigned long until;   // 끝나는 시각
  int level;
  int repeats;           // 남은 반복 (경고 3연타용)
  unsigned long gapUntil;
  int onMs, offMs;
};
Pulse pl = {0, 0, 0, 0, 0, 0};
Pulse pr = {0, 0, 0, 0, 0, 0};
int rhythmL = 0, rhythmR = 0;           // 리듬이 주는 기본 세기

float ledNow = 0, ledTarget = 0;
unsigned long lastLed = 0;

void startPulse(Pulse &p, int level, int onMs, int offMs, int repeats) {
  unsigned long now = millis();
  p.level = min(level, PWM_MAX);
  p.onMs = onMs; p.offMs = offMs;
  p.repeats = repeats - 1;
  p.until = now + onMs;
  p.gapUntil = 0;
}

int pulseLevel(Pulse &p) {
  unsigned long now = millis();
  if (now < p.until) return p.level;
  if (p.repeats > 0) {
    if (p.gapUntil == 0) p.gapUntil = p.until + p.offMs;
    if (now >= p.gapUntil) {
      p.repeats--;
      p.until = now + p.onMs;
      p.gapUntil = 0;
      return p.level;
    }
  }
  return -1;   // 펄스 없음 → 리듬 값 사용
}

void setRhythm(Rhythm r) {
  rhythm = r;
  rhythmT0 = millis();
  nextEvent = millis();
  rhythmL = rhythmR = 0;
}

void updateRhythm() {
  unsigned long now = millis();
  switch (rhythm) {
    case R_NONE:
      rhythmL = rhythmR = 0;
      break;
    case R_ANXIOUS:   // 가볍고 불규칙: 짧은 톡톡, 간격이 들쭉날쭉, 어느 발일지 모름
      if (now >= nextEvent) {
        if (anxOn) {
          rhythmL = rhythmR = 0;
          anxOn = false;
          nextEvent = now + random(150, 750);
        } else {
          int lvl = random(110, 160);
          if (random(2)) rhythmL = lvl; else rhythmR = lvl;
          anxOn = true;
          nextEvent = now + random(60, 120);
        }
      }
      break;
    case R_STROLL: {  // 느리고 고른 발걸음: 왼 250ms … 오 250ms … (약 66걸음/분)
      unsigned long ph = (now - rhythmT0) % 1800;
      rhythmL = (ph < 250) ? 120 : 0;
      rhythmR = (ph >= 900 && ph < 1150) ? 120 : 0;
      break;
    }
    case R_STEADY: {  // 길고 일정: 양발 600ms 켜짐 / 400ms 쉼
      unsigned long ph = (now - rhythmT0) % 1000;
      rhythmL = rhythmR = (ph < 600) ? 150 : 0;
      break;
    }
    case R_FADE: {    // 3막: 8초 동안 잦아듦
      unsigned long t = now - rhythmT0;
      if (t > 8000) { setRhythm(R_NONE); break; }
      float k = 1.0 - t / 8000.0;
      unsigned long ph = t % 1400;
      int lvl = (int)(140 * k * k);
      rhythmL = (ph < 300) ? lvl : 0;
      rhythmR = (ph >= 700 && ph < 1000) ? lvl : 0;
      break;
    }
  }
}

void handle(char c) {
  switch (c) {
    case 'L': startPulse(pl, 220, 120, 80, 3); break;
    case 'R':
      if (ONE_SHOE) startPulse(pl, 220, 450, 0, 1);
      else startPulse(pr, 220, 120, 80, 3);
      break;
    case 'B': startPulse(pl, 200, 900, 0, 1); startPulse(pr, 200, 900, 0, 1); break;
    case 'l': startPulse(pl, 190, 180, 0, 1); break;
    case 'r':
      if (ONE_SHOE) startPulse(pl, 190, 90, 110, 2);
      else startPulse(pr, 190, 180, 0, 1);
      break;
    case '1': setRhythm(R_ANXIOUS); break;
    case '2': setRhythm(R_STROLL); break;
    case '3': setRhythm(R_STEADY); break;
    case '4': setRhythm(R_FADE); break;
    case 'S': setRhythm(R_NONE); pl.until = pr.until = 0; pl.repeats = pr.repeats = 0; break;
    default:
      if (c >= 'a' && c <= 'j') {
        float x = (c - 'a') / 9.0;
        ledTarget = 255.0 * x * x;     // 감마 보정
      }
  }
}

void setup() {
  pinMode(PIN_L, OUTPUT);
  pinMode(PIN_R, OUTPUT);
  pinMode(PIN_LED, OUTPUT);
  Serial.begin(9600);
  randomSeed(analogRead(A0));
  // 부팅 확인: 왼발 → 오른발 → LED
  analogWrite(PIN_L, 150); delay(150); analogWrite(PIN_L, 0);
  analogWrite(PIN_R, 150); delay(150); analogWrite(PIN_R, 0);
  analogWrite(PIN_LED, 120); delay(200); analogWrite(PIN_LED, 0);
  Serial.println("RED SHOES ready");
}

void loop() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\n' || c == '\r' || c == ' ') continue;
    handle(c);
  }
  updateRhythm();
  int a = pulseLevel(pl);
  int b = pulseLevel(pr);
  int outL = a >= 0 ? a : rhythmL;
  int outR = b >= 0 ? b : rhythmR;
  if (ONE_SHOE) outL = max(outL, outR);   // 양발 리듬을 한 짝에 합침
  analogWrite(PIN_L, min(PWM_MAX, outL));
  analogWrite(PIN_R, min(PWM_MAX, outR));

  unsigned long now = millis();
  if (now - lastLed >= 10) {          // LED 부드럽게 (약 1.5초에 목표 도달)
    lastLed = now;
    ledNow += (ledTarget - ledNow) * 0.03;
    float glow = ledNow;
    if (ledTarget > 200) glow *= 0.85 + 0.15 * sin(now / 450.0);   // 최대일 때 숨쉬듯
    analogWrite(PIN_LED, (int)constrain(glow, 0, 255));
  }
}
