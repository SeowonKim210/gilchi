// RED SHOES · 3막 도시 불빛 (빌보드 점)
// uv.x = 모서리 번호(0..3) + seed, uv.y = 높이/100m, uv.z = 0 창문 / 1 가로등
uniform vec4 uLight;   // x 크기 배율, y 표시(0..1), z 시간, w 미사용
out Vert {
	vec3 uv;
	vec2 corner;
	float seed;
} oVert;

void main()
{
	vec3 pos = TDPos();
	float ci = floor(RS_UV.x + 0.001);
	float seed = fract(RS_UV.x);
	vec2 off = vec2(ci == 1.0 || ci == 2.0 ? 1.0 : -1.0, ci >= 2.0 ? 1.0 : -1.0);
	float bake = RS_UV.z > 0.5 ? 0.014 : 0.016;          // 빌드 때 구운 반지름 (단위)
	vec3 center = pos - vec3(off * bake, 0.0);
	mat4 ci4 = RS_CAMINV;
	vec3 right = normalize(ci4[0].xyz);
	vec3 up = normalize(ci4[1].xyz);
	float s = (RS_UV.z > 0.5 ? 0.030 : 0.022) * uLight.x * (0.6 + 0.8 * seed);
	vec3 p = center + (right * off.x + up * off.y) * s;
	vec4 wp = TDDeform(p);
	oVert.uv = RS_UV.xyz;
	oVert.corner = off;
	oVert.seed = seed;
	gl_Position = TDWorldToProj(wp);
}
