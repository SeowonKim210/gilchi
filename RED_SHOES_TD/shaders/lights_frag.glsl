// RED SHOES · 도시 불빛
uniform vec4 uLight;   // x 크기, y 표시, z 시간
in Vert {
	vec3 uv;
	vec2 corner;
	float seed;
} iVert;
out vec4 oFragColor;

void main()
{
	TDCheckDiscard();
	float r = length(iVert.corner);
	float dot_ = exp(-r * r * 5.0);
	float street = step(0.5, iVert.uv.z);
	vec3 c = mix(mix(vec3(1.0, 0.86, 0.62), vec3(0.867, 0.855, 0.835), step(0.82, iVert.seed)), vec3(0.98, 0.90, 0.80), street);   // 가로등도 노란 길과 구분되게 흰빛
	float tw = 0.6 + 0.4 * sin(uLight.z * (0.7 + 2.3 * iVert.seed) + iVert.seed * 40.0);
	float on = step(0.18, fract(iVert.seed * 7.31));           // 꺼진 창문도 있음
	float a = dot_ * tw * mix(on, 1.0, street) * uLight.y * (0.55 + 0.45 * street);
	oFragColor = TDOutputSwizzle(vec4(c * a, 0.0));
}
