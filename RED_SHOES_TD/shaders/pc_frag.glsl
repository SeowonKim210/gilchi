// RED SHOES · 포인트 클라우드 픽셀 셰이더 — 부드러운 원형 점 (가산 합성)
in PC {
	vec4 col;
	vec2 q;
} iV;
out vec4 oFragColor;

void main()
{
	float r = length(iV.q);
	if (r > 1.0) discard;
	float k = 1.0 - smoothstep(0.35, 1.0, r);
	oFragColor = TDOutputSwizzle(vec4(iV.col.rgb * k, 0.0));
}
