// RED SHOES · 노란길 / 최단 경로 / 이탈 갈래 / 별자리
// uv = (누적 거리 0..1, 폭 0..1, 경로 ID)
// sPathData 행0: r 진행(0..1), g 밝기, b 모드(0 내비 / 1 노란길 / 2 이탈(빨강) / 3 인정된 이탈), a 머리 밝기
//           행1: rgb 색, a 길이(km)
uniform sampler2D sPathData;
uniform vec4 uPath;   // x 시간, y 별자리(3막 0..1), z 전체 밝기, w 선 굵기 배율
in Vert {
	vec3 uv;
	vec3 wpos;
	vec3 nrm;
} iVert;
out vec4 oFragColor;

float hash(float n) { return fract(sin(n) * 43758.5453); }

void main()
{
	TDCheckDiscard();
	int id = int(iVert.uv.z + 0.5);
	vec4 pd = texelFetch(sPathData, ivec2(id, 0), 0);
	vec4 pc = texelFetch(sPathData, ivec2(id, 1), 0);
	if (pd.g <= 0.001) { discard; }
	float u = iVert.uv.x;
	float lenM = max(pc.a * 1000.0, 1.0);
	float behind = (pd.r - u) * lenM;                     // 머리 뒤 거리(m)
	float shown = smoothstep(-2.0, 1.5, behind);
	float d = abs(iVert.uv.y - 0.5) * 2.0;
	float w = uPath.w;
	float core = 1.0 - smoothstep(0.07 * w, 0.13 * w, d);
	float glow = exp(-d * d * 7.0 / (w * w)) * 0.42;
	float mode = pd.b;
	vec3 col = pc.rgb;
	float t = uPath.x;

	float body = core * 1.35 + glow;
	if (mode < 0.5) {
		// 내비 최단 경로: 앞길은 점선으로 흐르고, 지나온 길은 실선
		float dash = 0.45 + 0.55 * step(0.45, fract(u * lenM / 16.0 - t * 1.4));
		float ahead = 1.0 - shown;
		body = core * mix(1.3, 0.9 * dash, ahead) + glow * mix(1.0, 0.35, ahead);
		shown = 1.0;
	} else if (mode > 1.5 && mode < 2.5) {
		// 이탈 갈래: 빨간 깜빡임
		body *= 0.75 + 0.25 * sin(t * 9.0);
	}
	// 동화 속 노란 벽돌길: 걸어온 구간은 엇갈려 쌓은 금빛 벽돌로 깔림 (가까이서 볼 때 보임)
	float brick = 0.0;
	if (mode > 0.5 && mode < 1.5) {
		float wM = 30.0 * w;
		float along = u * lenM;
		float across = (iVert.uv.y - 0.5) * wM;
		float row = floor(across / 1.15);
		float bx = along / 2.3 + 0.5 * mod(row, 2.0);
		vec2 f = vec2(fract(bx), fract(across / 1.15));
		float mortar = smoothstep(0.0, 0.07, f.x) * smoothstep(1.0, 0.93, f.x) * smoothstep(0.0, 0.12, f.y) * smoothstep(1.0, 0.88, f.y);
		float zone = 1.0 - smoothstep(0.24, 0.30, d);
		float tone = 0.62 + 0.45 * hash(floor(bx) * 7.13 + row * 3.71);
		brick = zone * mortar * tone * (1.0 - uPath.y);
	}
	body = max(body, 0.0) + brick * 0.85;
	// 요정의 금가루: 길 주변에 반짝이는 작은 알갱이
	float gk = floor(u * lenM / 1.7);
	float gpos = hash(gk * 1.31 + float(id) * 9.0);
	float goff = (hash(gk * 2.77) - 0.5) * 0.7;
	float gs = exp(-(pow((fract(u * lenM / 1.7) - gpos) * 1.7, 2.0) + pow((iVert.uv.y - 0.5 - goff * 0.5) * 30.0 * w, 2.0)) / 0.18);
	float gtw = pow(0.5 + 0.5 * sin(t * (2.0 + 4.0 * hash(gk)) + hash(gk * 5.1) * 6.28), 6.0);
	body += gs * gtw * 2.2 * step(0.55, hash(gk * 4.3 + float(id)));
	// 길을 따라 흐르는 빛 알갱이 (이미 그려진 구간에서 앞으로 흐름)
	if (mode > 0.5) {
		float ph = fract(u * lenM / 34.0 - t * 0.55 + float(id) * 0.37);
		float photon = exp(-pow((ph - 0.5) * 9.0, 2.0)) * (1.0 - smoothstep(0.0, 0.25, d));
		body += photon * 1.1 * shown;
	}
	// 머리 (걷는 지점)
	float head = exp(-max(behind, 0.0) / 14.0) * step(-2.0, behind) * pd.a;
	// 걷는 지점 = 빨간 구두: 루비빛 반짝임 (가운데는 흰빛)
	vec3 ruby = mix(vec3(1.0, 0.12, 0.22), vec3(1.0, 0.85, 0.85), core);
	vec3 c = col * body * shown + ruby * head * (core * 2.6 + glow * 2.4);
	// 오래된 자취는 조금 은은하게
	c *= mix(0.62, 1.0, exp(-max(behind, 0.0) / 700.0));
	// 별자리: 길이 저마다의 별이 되어 반짝임 (간격·크기·밝기가 제각각인 노란 별)
	float sp = 24.0;
	float k = floor(u * lenM / sp);
	float jit = hash(k * 1.7 + float(id) * 11.0) - 0.5;
	float s = fract(u * lenM / sp) - 0.5 - jit * 0.45;
	float big = step(0.72, hash(k * 3.1 + float(id) * 5.0));
	float spread = mix(5.0, 14.0, big);
	float star = exp(-(s * s * sp * sp + d * d * 40.0) / spread);
	float tw = 0.5 + 0.5 * sin(t * (1.2 + 2.4 * hash(k + float(id) * 13.0)) + hash(k) * 6.28);
	vec3 starCol = mix(vec3(1.0, 0.86, 0.52), vec3(1.0, 0.96, 0.85), big);
	c = mix(c, col * 0.14 * (core + glow * 0.5) * shown + starCol * star * tw * mix(1.6, 3.4, big) * shown, uPath.y);
	c *= pd.g * uPath.z;
	oFragColor = TDOutputSwizzle(vec4(c, 0.0));
}
