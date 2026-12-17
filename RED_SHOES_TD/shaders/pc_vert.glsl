// RED SHOES · 포인트 클라우드 (라이다 스캔) 버텍스 셰이더
// 작은 사각형 1개를 점 개수만큼 인스턴싱 → 각 인스턴스가 sPC 텍스처의 한 픽셀(점 1개)
// sPC: rgb 월드 위치, a = 종류 + 0.999 × 밝기 (-1 = 빈 칸)
// TouchDesigner: RS_INSTANCE = TDInstanceID(), RS_VIEW/RS_PROJ = uTDMats[..].cam / .proj, RS_CORNER = TDPos().xy*2
uniform sampler2D sPC;
uniform vec4 uPC;     // x 점 크기(px, 1280 기준), y 전체 밝기, z 시간, w 밤(0..1)
uniform vec4 uScan;   // xy 스캔 중심(월드), z 스캔 링 반경, w 세기
uniform vec4 uFog;    // xy 화면 중심(월드), z 반경, w 강도
uniform vec4 uLook;   // x 따뜻함, y 밤, z 시간, w 표시
uniform vec4 uFlow;   // x 흔들림 폭(월드), y 공간 주파수, z 시간, w 위로 떠오름
uniform vec4 uRes;    // xy 렌더 해상도, z 밝기 배율(0이면 1), w 크기 배율(0이면 1)
out PC {
	vec4 col;
	vec2 q;
} oV;

float hash(float n) { return fract(sin(n * 12.9898) * 43758.5453); }

void main()
{
	int id = RS_INSTANCE;
	ivec2 ts = textureSize(sPC, 0);
	vec4 d = texelFetch(sPC, ivec2(id % ts.x, id / ts.x), 0);
	oV.q = RS_CORNER;
	if (d.a < 0.0) {
		oV.col = vec4(0.0);
		gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
		return;
	}
	float kind = floor(d.a + 0.0005);
	float inten = clamp(fract(d.a) / 0.999, 0.0, 1.0);
	vec3 p = d.xyz;
	// 숨 쉬는 도시: 점들이 아주 느린 흐름장에 실려 미세하게 흔들림 (길을 잃는 순간 크게 흐트러짐)
	float hid = hash(float(id) * 0.731);
	vec3 q = p * uFlow.y + vec3(0.0, 0.0, uFlow.z * 0.12);
	vec3 flow = vec3(sin(q.y * 1.7 + q.z * 2.3 + q.x * 0.3), sin(q.z * 1.9 + q.x * 1.3), sin(q.x * 2.1 + q.y * 1.1) * 0.5)
	          + 0.5 * vec3(sin(q.y * 4.3 - uFlow.z * 0.37 + q.x * 1.7), sin(q.x * 3.9 + uFlow.z * 0.29), 0.0);
	p += flow * uFlow.x * (0.4 + 0.6 * hid);
	p.z += uFlow.w * hid * hid;

	// ── 종류별 색 (밤의 라이다 스캔: 차가운 흰색 + 궁궐만 붉은 기)
	vec3 c;
	float a;
	if (kind < 0.5)       { c = vec3(0.682, 0.663, 0.627); a = 0.30; }       // 일반 벽 (#aeaaa2)
	else if (kind < 1.5)  { c = vec3(0.867, 0.855, 0.835); a = 0.40; }       // 궁궐·문화재 벽 (#dddad5)
	else if (kind < 2.5)  { c = vec3(0.867, 0.855, 0.835); a = 0.45; }       // 랜드마크
	else if (kind < 3.5)  { c = vec3(0.867, 0.855, 0.835); a = 0.30; }       // 지붕 (#dddad5)
	else if (kind < 4.5)  { c = vec3(0.867, 0.855, 0.835); a = 0.42; }       // 궁궐 지붕
	else if (kind < 5.5)  { c = vec3(0.92, 0.91, 0.89); a = 0.70; }          // 윤곽선
	else if (kind < 6.5)  { c = vec3(0.565, 0.561, 0.537); a = 0.26; }       // 간선도로 (#908f89, 횡단보도 줄무늬색)
	else if (kind < 7.5)  { c = vec3(0.565, 0.561, 0.537); a = 0.2; }        // 골목·보행로
	else if (kind < 8.5)  { c = vec3(0.38, 0.40, 0.384); a = 0.20; }         // 바닥 (#616662)
	else if (kind < 9.5)  { c = vec3(0.24, 0.275, 0.263); a = 0.30; }        // 공원 (#3d4643)
	else if (kind < 10.5) { c = vec3(0.30, 0.38, 0.37); a = 0.30; }          // 물
	else                  { c = vec3(0.565, 0.561, 0.537); a = 0.20; }       // 궁궐 마당

	// 야경: 벽·지붕 점 중 일부는 켜진 창문처럼 따뜻한 흰빛으로 반짝 (노란 길보다는 훨씬 희게)
	float hw = hash(float(id) * 1.37 + 0.5);
	float lit = (kind < 4.5 && hw < 0.05) ? 1.0 : 0.0;
	if (lit > 0.5) { c = vec3(1.0, 0.86, 0.66); a = 0.9 + 1.4 * fract(hw * 97.0); }   // 촛불처럼 따뜻한 창문
	// 높이에 따른 미세한 고도색 (낮은 곳은 깊은 청색, 높은 곳은 흰빛)
	float hz = clamp(p.z / 0.9, 0.0, 1.0);
	c = mix(c * vec3(0.55, 0.62, 0.60), c, 0.45 + 0.55 * hz);   // 낮은 곳은 키아트 아스팔트 청회색으로
	c = mix(c, c * vec3(0.82, 0.9, 1.12), (1.0 - lit) * 0.5);   // 동화 속 달빛
	a *= 0.55 + 0.9 * inten;

	// 2막: 노을빛 / 3막: 밤
	c = mix(c, c * vec3(1.18, 0.92, 0.72), uLook.x * 0.6);
	c = mix(c, c * vec3(0.8, 0.86, 0.86), uPC.w);
	a *= mix(1.0 - 0.45 * uPC.w, 1.0 + 1.3 * uPC.w, lit);   // 밤이 깊을수록 다른 점은 가라앉고 창문 불빛만 또렷

	// ── 스캔: 중심에서 퍼져 나가는 빛의 링 + 지나간 자리의 잔광
	float r = length(p.xy - uScan.xy);
	float ring = exp(-pow((r - uScan.z) / 0.10, 2.0));
	float trail = smoothstep(uScan.z, uScan.z - 1.6, r) * step(r, uScan.z);
	c = mix(c, vec3(0.92, 0.91, 0.89), ring * 0.8);
	a *= 1.0 + uScan.w * (ring * 3.2 + trail * 0.35);
	// 스캐너 숨결: 점마다 아주 느린 깜빡임
	a *= 0.85 + 0.15 * sin(uPC.z * 1.7 + hash(float(id)) * 6.283);

	// ── 거리 안개 (화면 중심 반경 밖은 어둠 속으로)
	float fd = length(p.xy - uFog.xy);
	a *= 1.0 - smoothstep(uFog.z * 0.45, uFog.z * 1.05, fd) * uFog.w;
	a *= uPC.y * (uRes.z > 0.0 ? uRes.z : 1.0);

	vec4 vp = RS_VIEW * vec4(p, 1.0);
	vec4 cp = RS_PROJ * vp;
	float dist = max(-vp.z, 0.05);
	// 가까운 점은 크게, 먼 점은 작게 (최소 0.7px) → 깊이감
	float sz = uPC.x * (uRes.w > 0.0 ? uRes.w : 1.0) * clamp(7.0 / dist, 0.65, 2.4) * (uRes.x / 1280.0);
	// 화면에서 1px 보다 작아지는 점은 크기 대신 밝기를 줄여 깜빡임 방지
	a *= clamp(sz / (0.9 * uRes.x / 1280.0), 0.35, 1.0);
	cp.xy += oV.q * sz / uRes.xy * cp.w;
	oV.col = vec4(c * a, a);
	gl_Position = cp;
}
