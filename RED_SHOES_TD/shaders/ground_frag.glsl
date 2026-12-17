// RED SHOES · 바닥 (공원 0 / 물 1 / 궁궐·사적 2)
uniform vec4 uLook;
uniform vec4 uFog;
uniform vec4 uBg;
in Vert {
	vec3 uv;
	vec3 wpos;
	vec3 nrm;
} iVert;
out vec4 oFragColor;

void main()
{
	TDCheckDiscard();
	float k = iVert.uv.z;
	vec3 park  = mix(mix(vec3(0.060, 0.105, 0.105), vec3(0.085, 0.100, 0.060), uLook.x), vec3(0.015, 0.030, 0.030), uLook.y);
	vec3 water = mix(mix(vec3(0.050, 0.120, 0.190), vec3(0.110, 0.160, 0.200), uLook.x), vec3(0.020, 0.050, 0.100), uLook.y);
	vec3 pal   = mix(mix(vec3(0.085, 0.090, 0.110), vec3(0.140, 0.105, 0.080), uLook.x), vec3(0.030, 0.026, 0.030), uLook.y);
	vec3 c = k < 0.5 ? park : (k < 1.5 ? water : pal);
	if (k > 2.5) {
		// 지도 바탕판: 50m 격자 + 200m 굵은 격자, 1막엔 내비처럼 또렷하게, 밤엔 거의 사라짐
		vec2 g = iVert.wpos.xy * 2.0;                 // 1.0 = 50 m
		vec2 f = abs(fract(g) - 0.5);
		float fine = 1.0 - smoothstep(0.0, 0.035, min(f.x, f.y) - 0.465 + 0.035);
		vec2 g2 = iVert.wpos.xy * 0.5;
		vec2 f2 = abs(fract(g2) - 0.5);
		float major = 1.0 - smoothstep(0.0, 0.012, min(f2.x, f2.y) - 0.488 + 0.012);
		vec3 base = uBg.rgb * 0.85;
		vec3 lineC = mix(vec3(0.20, 0.34, 0.48), vec3(0.36, 0.24, 0.14), uLook.x);
		float vis = (1.0 - uLook.y * 0.85);
		c = base + lineC * (fine * 0.10 + major * 0.22) * vis;
	}
	if (k > 0.5 && k < 1.5) {
		float sh = sin(iVert.wpos.x * 60.0 + uLook.z * 1.3) * sin(iVert.wpos.y * 47.0 - uLook.z * 0.9);
		c += vec3(0.15, 0.25, 0.35) * smoothstep(0.75, 1.0, sh) * (0.3 + 0.7 * uLook.y);
	}
	float d = length(iVert.wpos.xy - uFog.xy);
	c = mix(c, uBg.rgb, smoothstep(uFog.z * 0.55, uFog.z, d) * uFog.w);
	float a = uLook.w;
	oFragColor = TDOutputSwizzle(vec4(c * a, a));
}
