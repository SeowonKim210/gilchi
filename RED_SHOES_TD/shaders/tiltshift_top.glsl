// RED SHOES · 틸트시프트 (도시 모형처럼 보이는 초점 띠)
// 입력0 장면. 초점 띠에서 멀어질수록 원형(보케) 블러가 커짐
uniform vec4 uTilt;    // x 초점 높이(0 아래~1 위), y 초점 띠 반폭, z 최대 블러(px), w 세기(0..1)
out vec4 fragColor;

void main()
{
	vec2 uv = vUV.st;
	vec2 px = 1.0 / uTDOutputInfo.res.zw;
	float dist = max(0.0, abs(uv.y - uTilt.x) - uTilt.y);
	float r = clamp(dist / 0.35, 0.0, 1.0);
	r = r * r * uTilt.z * uTilt.w;
	vec3 acc = texture(sTD2DInputs[0], uv).rgb;
	float wsum = 1.0;
	if (r > 0.5) {
		// 골든 앵글 나선 샘플 32개
		for (int i = 1; i <= 32; i++) {
			float fi = float(i);
			float a = fi * 2.39996323;
			float rr = sqrt(fi / 32.0) * r;
			vec2 o = vec2(cos(a), sin(a)) * rr * px;
			vec3 sc = texture(sTD2DInputs[0], uv + o).rgb;
			float w = 1.0 + dot(sc, vec3(0.3, 0.6, 0.1)) * 2.0;   // 밝은 점이 동그랗게 번짐
			acc += sc * w;
			wsum += w;
		}
	}
	vec3 c = acc / wsum;
	fragColor = TDOutputSwizzle(vec4(c, 1.0));
}
