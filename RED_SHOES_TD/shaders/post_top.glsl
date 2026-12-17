// RED SHOES · 최종 합성 (GLSL TOP)
// 입력0 장면(배경+렌더), 입력1 블룸, 입력2 HUD(프리멀티플라이드)
uniform vec4 uGrade;   // x warm, y night, z time, w 이탈 경고(0..1)
uniform vec4 uFade;    // x 장면 밝기, y 흰 플래시, z 색수차, w 미사용
out vec4 fragColor;

float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

vec3 aces(vec3 x) {
	return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

void main()
{
	vec2 uv = vUV.st;
	vec2 cc = uv - 0.5;
	float ca = uFade.z * 0.006 + 0.0008;
	vec3 s;
	s.r = texture(sTD2DInputs[0], uv + cc * ca).r;
	s.g = texture(sTD2DInputs[0], uv).g;
	s.b = texture(sTD2DInputs[0], uv - cc * ca).b;
	vec3 bloom = texture(sTD2DInputs[1], uv).rgb;
	if (any(isnan(s)) || any(isinf(s))) s = vec3(0.0);
	if (any(isnan(bloom)) || any(isinf(bloom))) bloom = vec3(0.0);
	s = max(s, vec3(0.0)); bloom = max(bloom, vec3(0.0));
	vec3 col = s + bloom * (0.9 + 0.5 * uGrade.y);

	// 막별 색보정: 1막 청회색 / 2막 금빛 / 3막 밤
	vec3 cold = vec3(0.86, 0.97, 1.10);
	vec3 warm = vec3(1.07, 1.00, 0.90);
	vec3 night = vec3(0.92, 0.95, 1.08);
	vec3 tint = mix(mix(cold, warm, uGrade.x), night, uGrade.y);
	col *= tint;
	float lum = dot(col, vec3(0.299, 0.587, 0.114));
	col = mix(vec3(lum), col, mix(0.72, 1.0, uGrade.x));     // 1막은 채도 낮게

	// 이탈 경고: 붉은 가장자리
	float vig = smoothstep(0.25, 0.85, length(cc * vec2(1.25, 1.0)));
	col = mix(col, col * vec3(0.55, 0.6, 0.75), uGrade.w * vig);   // 길을 잃는 순간: 붉은 경고 대신 주변이 어둡게 가라앉음

	col = aces(col * 1.05);
	col *= 1.0 - 0.42 * smoothstep(0.35, 0.95, length(cc * vec2(1.15, 1.0)));
	col *= uFade.x;
	col += uFade.y;

	// 떠다니는 빛 먼지 (보케) — 2막 금빛, 3막 은빛
	vec2 asp = vec2(uTDOutputInfo.res.z / uTDOutputInfo.res.w, 1.0);
	vec3 dust = vec3(0.0);
	for (int i = 0; i < 26; i++) {
		float fi = float(i);
		vec2 seed = vec2(hash(vec2(fi, 1.7)), hash(vec2(fi, 9.2)));
		vec2 pos = fract(seed + vec2(0.006, 0.012) * uGrade.z * (0.4 + seed.y));
		float sz = mix(0.006, 0.028, hash(vec2(fi, 4.4)));
		float dd = length((uv - pos) * asp);
		float disc = smoothstep(sz, sz * 0.75, dd) * (0.55 + 0.45 * sin(uGrade.z * (0.5 + seed.x) + fi));
		dust += disc * mix(vec3(1.0, 0.78, 0.42), vec3(0.75, 0.85, 1.0), uGrade.y);
	}
	col += dust * 0.07 * max(uGrade.x * (1.0 - uGrade.y), uGrade.y * 0.8);

	// 막 전환: 노이즈 디졸브 (가장자리 금빛)
	if (uFade.w > 0.001) {
		float nz = hash(floor(uv * vec2(96.0, 54.0))) * 0.35 + 0.65 * (0.5 + 0.5 * sin(uv.x * 9.0 + uv.y * 6.0 + hash(floor(uv * 12.0)) * 6.28));
		float edge = smoothstep(uFade.w - 0.08, uFade.w, nz) - smoothstep(uFade.w, uFade.w + 0.02, nz);
		col = mix(col, vec3(0.0), step(nz, uFade.w));
		col += vec3(1.0, 0.7, 0.3) * edge * 0.8;
	}

	vec4 hud = texture(sTD2DInputs[2], uv);
	col = col * (1.0 - hud.a) + hud.rgb;

	col += (hash(uv * 1000.0 + fract(uGrade.z * 7.0)) - 0.5) * 0.022;
	fragColor = TDOutputSwizzle(vec4(col, 1.0));
}
