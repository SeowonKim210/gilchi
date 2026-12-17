// RED SHOES · 오로라 커튼 픽셀 셰이더 (가산 합성)
// 바닥은 경로 색으로 또렷하게, 위로 갈수록 보랏빛으로 번지며 사라짐. 세로 광선이 천천히 흐름
// sPathData 는 paths 와 같음: 행0 (진행, 밝기, 모드, 머리), 행1 (rgb, 길이 km)
uniform sampler2D sPathData;
uniform vec4 uCurtain;   // x 시간, y 높이, z 흔들림, w 전체 밝기
in Vert {
	vec3 uv;
	vec3 wpos;
	vec3 nrm;
} iVert;
out vec4 oFragColor;

float ch(float n) { return fract(sin(n) * 43758.5453); }
float cn(float x)
{
	float i = floor(x), f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(ch(i), ch(i + 1.0), f);
}

void main()
{
	TDCheckDiscard();
	int id = int(iVert.uv.z + 0.5);
	vec4 pd = texelFetch(sPathData, ivec2(id, 0), 0);
	vec4 pc = texelFetch(sPathData, ivec2(id, 1), 0);
	if (pd.g <= 0.001) { discard; }
	float u = iVert.uv.x, v = iVert.uv.y;
	float lenM = max(pc.a * 1000.0, 1.0);
	float behind = (pd.r - u) * lenM;
	float shown = smoothstep(-4.0, 30.0, behind);
	float t = uCurtain.x;
	float x = u * lenM;

	// 세로 광선: 여러 주파수의 노이즈를 곱해 커튼 주름을 만듦
	float r1 = cn(x * 0.035 + t * 0.22 + float(id) * 7.0);
	float r2 = cn(x * 0.21 - t * 0.6 + float(id) * 3.0);
	float r3 = cn(x * 0.9 + t * 1.1);
	float rays = pow(r1 * 0.6 + r2 * 0.4, 2.2) * (0.6 + 0.4 * r3);
	// 높이 방향: 바닥 가장자리는 선명, 위로는 지수적으로 흐려짐 (광선마다 높이가 다름)
	float reach = 0.35 + 0.65 * r1;
	float vert = smoothstep(0.0, 0.035, v) * exp(-v * 2.4 / reach);
	float rim = exp(-v * 30.0) * 0.6;
	float band = vert * (0.25 + 1.6 * rays) + rim;

	vec3 c0 = pc.rgb;
	vec3 c1 = mix(pc.rgb.zxy, vec3(0.42, 0.30, 1.0), 0.6);
	vec3 col = mix(c0, c1, smoothstep(0.08, 0.85, v));

	float mode = pd.b;
	float k = 1.0;
	if (mode < 0.5) k = 0.35;                                 // 최단 경로: 낮고 차가운 벽
	else if (mode > 1.5 && mode < 2.5) k = 0.8 + 0.4 * sin(t * 9.0);   // 이탈 갈래: 붉게 일렁임
	float head = exp(-max(behind, 0.0) / 80.0) * step(-4.0, behind) * pd.a;
	vec3 c = col * band * shown * k * (1.0 + head * 1.4);
	c *= pd.g * uCurtain.w;
	oFragColor = TDOutputSwizzle(vec4(c, 0.0));
}
