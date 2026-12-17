// RED SHOES · 도로망 (0 보행로 / 1 골목 / 2 간선)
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
	float cls = iVert.uv.z;
	float d = abs(iVert.uv.y - 0.5) * 2.0;
	float body = 1.0 - smoothstep(0.55, 1.0, d);
	vec3 cold = vec3(0.20, 0.27, 0.36), warm = vec3(0.23, 0.18, 0.15), night = vec3(0.07, 0.08, 0.12);
	vec3 c = mix(mix(cold, warm, uLook.x), night, uLook.y);
	c *= (cls > 1.5) ? 1.0 : (cls > 0.5 ? 0.72 : 0.50);
	float dd = length(iVert.wpos.xy - uFog.xy);
	c = mix(c, uBg.rgb, smoothstep(uFog.z * 0.55, uFog.z, dd) * uFog.w);
	float a = body * uLook.w;
	oFragColor = TDOutputSwizzle(vec4(c * a, a));
}
