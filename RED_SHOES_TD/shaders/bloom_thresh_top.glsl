// RED SHOES · 블룸용 밝은 부분 추출 (NaN·음수 안전)
uniform vec4 uThresh;   // x 임계값, y 강도
out vec4 fragColor;
void main()
{
	vec3 c = texture(sTD2DInputs[0], vUV.st).rgb;
	if (any(isnan(c)) || any(isinf(c))) c = vec3(0.0);
	c = max(c, vec3(0.0));
	float l = max(c.r, max(c.g, c.b));
	float k = clamp((l - uThresh.x) / 0.6, 0.0, 1.0);
	fragColor = TDOutputSwizzle(vec4(c * k * uThresh.y, 1.0));
}
