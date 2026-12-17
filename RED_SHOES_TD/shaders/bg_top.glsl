// RED SHOES · 배경 (GLSL TOP, 입력 없음) — 지도 바깥 바닥과 하늘빛
uniform vec4 uBgCol;   // rgb 배경색
uniform vec4 uGrade;   // x warm, y night, z time
out vec4 fragColor;

float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453); }

void main()
{
	vec2 uv = vUV.st;
	vec2 c = uv - vec2(0.5, 0.55);
	float r = length(c * vec2(1.6, 1.0));
	vec3 col = uBgCol.rgb * (1.25 - 0.55 * r);
	// 동화책의 밤하늘: 화면 위쪽은 깊은 남색으로
	col = mix(col, vec3(0.030, 0.034, 0.075), smoothstep(0.35, 1.0, uv.y) * 0.85);
	// 2막 위쪽 노을빛 번짐
	col += vec3(0.20, 0.09, 0.03) * uGrade.x * (1.0 - uGrade.y) * smoothstep(0.2, 1.0, uv.y) * 0.6;
	// 3막 별가루
	vec2 g = floor(uv * vec2(320.0, 180.0));
	float s = step(0.9975, hash(g)) * (0.5 + 0.5 * sin(uGrade.z * (1.0 + 3.0 * hash(g + 3.1)) + hash(g) * 6.28));
	col += vec3(0.95, 0.93, 0.86) * s * (0.25 + 0.75 * uGrade.y) * 0.6;   // 별은 처음부터 은은하게, 3막에서 또렷하게
	fragColor = TDOutputSwizzle(vec4(col, 1.0));
}
