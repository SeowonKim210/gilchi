// RED SHOES · 실시간 도로 소통 (서울 실시간 도시데이터 ROAD_TRAFFIC_STTS)
// uv.x = 링크 길이(100m 단위), uv.z = 링크 인덱스 → sTraffic 텍셀 (r 혼잡 0/0.5/1, g 속도/60, b 유효)
uniform sampler2D sTraffic;
uniform vec4 uTraffic;  // x 표시(0..1), y 시간, z 흐름 속도 배율
in Vert {
	vec3 uv;
	vec3 wpos;
	vec3 nrm;
} iVert;
out vec4 oFragColor;

void main()
{
	TDCheckDiscard();
	int id = int(iVert.uv.z + 0.5);
	vec4 t = texelFetch(sTraffic, ivec2(id, 0), 0);
	float d = abs(iVert.uv.y - 0.5) * 2.0;
	float line = 1.0 - smoothstep(0.15, 0.55, d);
	float speed = max(t.g, 0.05);
	float f = fract(iVert.uv.x * 100.0 / 22.0 - uTraffic.y * speed * 1.6 * uTraffic.z);
	float dash = smoothstep(0.0, 0.08, f) * (1.0 - smoothstep(0.35, 0.5, f));
	vec3 calm = vec3(0.25, 0.85, 0.95), slow = vec3(1.0, 0.70, 0.20), jam = vec3(1.0, 0.25, 0.22);
	vec3 c = vec3(0.867, 0.855, 0.835);   // #dddad5   // 차 불빛 흐름: 노란 길과 겹치지 않게 차가운 흰빛 하나로
	float pulse = 1.0; float _unused = t.r > 0.75 ? 0.75 + 0.25 * sin(uTraffic.y * 5.0 + iVert.uv.x * 10.0) : 1.0;
	float a = (0.18 + 0.82 * dash) * line * t.b * uTraffic.x * 0.32 * pulse;
	oFragColor = TDOutputSwizzle(vec4(c * a, 0.0));
}
