// RED SHOES · 건물 (도시 모형)
// uv = (벽 높이비 0..1, 높이/100m, 종류 0 일반 / 1 궁궐·문화재 / 2 랜드마크)
uniform vec4 uLook;   // x 따뜻함(1막0→2막1), y 밤(3막), z 시간, w 표시(0..1)
uniform vec4 uFog;    // xy 화면 중심(월드), z 반경, w 강도
uniform vec4 uBg;     // 배경색 rgb
in Vert {
	vec3 uv;
	vec3 wpos;
	vec3 nrm;
} iVert;
out vec4 oFragColor;

void main()
{
	TDCheckDiscard();
	float h = iVert.uv.x;
	float kind = iVert.uv.z;
	vec3 n = normalize(iVert.nrm);
	float roof = step(0.5, n.z);
	vec3 L = normalize(vec3(-0.55, 0.25, 0.80));
	float diff = clamp(dot(n, L), 0.0, 1.0);

	vec3 wallC = vec3(0.105, 0.135, 0.185), roofC = vec3(0.180, 0.215, 0.275);
	vec3 wallW = vec3(0.092, 0.084, 0.090), roofW = vec3(0.200, 0.172, 0.160);
	vec3 wallN = vec3(0.022, 0.027, 0.045), roofN = vec3(0.040, 0.048, 0.072);
	vec3 wall = mix(mix(wallC, wallW, uLook.x), wallN, uLook.y);
	vec3 rf   = mix(mix(roofC, roofW, uLook.x), roofN, uLook.y);
	if (kind > 0.5 && kind < 1.5) {           // 궁궐: 단청 기와 톤
		rf = mix(rf, vec3(0.30, 0.10, 0.08), 0.45 * (1.0 - uLook.y));
	}
	vec3 c = mix(wall * (0.45 + 0.95 * diff) * (0.45 + 0.55 * h), rf * (0.85 + 0.35 * diff), roof);
	// 2막 서쪽 노을빛
	float west = pow(max(dot(n, vec3(-0.9, -0.2, 0.0)), 0.0), 2.0);
	c += uLook.x * (1.0 - uLook.y) * vec3(1.0, 0.58, 0.26) * west * 0.55 * h * h;
	c += uLook.x * (1.0 - uLook.y) * vec3(1.0, 0.70, 0.40) * roof * 0.05;
	// 모형의 윗선(엣지 라인)
	float edge = smoothstep(0.975, 1.0, h) * (1.0 - roof);
	vec3 edgeC = mix(vec3(0.35, 0.62, 0.80), vec3(1.0, 0.78, 0.48), uLook.x);
	c += edge * edgeC * 0.45 * (1.0 - 0.8 * uLook.y);
	// 창문: 층 3.6m × 칸 3.2m, 해 질수록(2막) 켜지고 밤(3막)엔 도시 불빛
	if (roof < 0.5 && kind < 0.5) {
		vec2 tng = normalize(vec2(-n.y, n.x));
		float hm = dot(iVert.wpos.xy, tng) * 100.0;      // 벽 가로 (m)
		float zm = iVert.wpos.z * 100.0;                  // 높이 (m)
		vec2 cell = vec2(hm / 3.2, zm / 3.6);
		vec2 id = floor(cell);
		vec2 fc = fract(cell);
		float win = step(0.22, fc.x) * step(fc.x, 0.78) * step(0.28, fc.y) * step(fc.y, 0.80) * step(1.0, id.y);
		float rnd = fract(sin(dot(id + floor(iVert.wpos.xy * 7.0), vec2(12.9898, 78.233))) * 43758.5453);
		float lit = step(rnd, mix(0.06, 0.55, max(uLook.x * 0.6, uLook.y)));
		vec3 warmW = mix(vec3(1.0, 0.78, 0.48), vec3(0.75, 0.86, 1.0), step(0.85, fract(rnd * 13.1)));
		float flick = 0.85 + 0.15 * sin(uLook.z * 0.7 + rnd * 40.0);
		c = mix(c, c * 0.7, win * 0.6);                                  // 꺼진 창은 살짝 어둡게
		c += warmW * win * lit * flick * mix(0.10, 0.85, uLook.y) * (0.4 + 0.6 * max(uLook.x, uLook.y));
	}
	// 랜드마크 살짝 밝게
	c *= (kind > 1.5) ? 1.18 : 1.0;
	// 원거리 안개
	float d = length(iVert.wpos.xy - uFog.xy);
	float fog = smoothstep(uFog.z * 0.55, uFog.z, d) * uFog.w;
	c = mix(c, uBg.rgb, fog);
	float a = uLook.w;
	TDAlphaTest(a);
	oFragColor = TDOutputSwizzle(vec4(c * a, a));
}
