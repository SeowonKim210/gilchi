// RED SHOES · 오로라 커튼 버텍스 셰이더
// 각 사람의 길(실제 도로 위 경로)을 따라 세로로 선 빛의 커튼. 바람처럼 옆으로 흔들리고 높이가 일렁임
// uv = (누적 거리 0..1, 높이 0..1, 경로 ID), N = 경로에 수직인 수평 방향
uniform vec4 uCurtain;   // x 시간, y 높이(월드 단위), z 흔들림 폭, w 전체 밝기
out Vert {
	vec3 uv;
	vec3 wpos;
	vec3 nrm;
} oVert;

float cn1(float x)
{
	float i = floor(x), f = fract(x);
	float a = fract(sin(i * 127.1) * 43758.5453);
	float b = fract(sin((i + 1.0) * 127.1) * 43758.5453);
	f = f * f * (3.0 - 2.0 * f);
	return mix(a, b, f) * 2.0 - 1.0;
}

void main()
{
	vec3 pos = TDPos();
	vec3 uv = RS_UV.xyz;
	vec3 n = RS_N;
	float h = uv.y;
	float t = uCurtain.x;
	float s = uv.x * 46.0 + uv.z * 3.7;
	float sway = (cn1(s * 0.55 + t * 0.32) * 0.7 + cn1(s * 1.9 - t * 0.55) * 0.3) * uCurtain.z * (0.25 + h);
	float top = uCurtain.y * (0.7 + 0.3 * cn1(s * 0.35 + t * 0.18 + 9.0));
	pos.z = 0.004 + h * top;
	pos.xy += n.xy * sway;
	vec4 wp = TDDeform(pos);
	oVert.uv = uv;
	oVert.wpos = wp.xyz;
	oVert.nrm = n;
	gl_Position = TDWorldToProj(wp);
}
