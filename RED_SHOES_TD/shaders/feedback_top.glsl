// RED SHOES · 이동 동선의 잔상 (피드백) — 길 레이어에만 적용
// 레퍼런스: 피드백으로 만든 스펙트럼 셰이프 — 이전 프레임을 아주 조금씩 키우며 겹쳐서
// 노란 길이 지나간 자리에 동심원처럼 퍼지는 잔상을 만들고, 잔상은 키아트의 회색으로 식어 감
// 입력0: 이번 프레임의 길, 입력1: 이전 결과(Feedback TOP)
uniform vec4 uFeedback;   // x 감쇠(0..1), y 확대(프레임당, 0.003 = 0.3%), z 시간, w 켜짐
uniform vec4 uFbTint;     // rgb 잔상이 식어 가는 색(키아트 #aeaaa2), a 프레임당 색 이동량
out vec4 fragColor;

void main()
{
	vec2 uv = vUV.st;
	vec2 px = uTDOutputInfo.res.xy;
	vec2 ctr = vec2(0.5, 0.52);
	vec2 b = ctr + (uv - ctr) / (1.0 + uFeedback.y);
	vec3 prev = (texture(sTD2DInputs[1], b + vec2(px.x, 0.0) * 0.5).rgb + texture(sTD2DInputs[1], b - vec2(px.x, 0.0) * 0.5).rgb
	           + texture(sTD2DInputs[1], b + vec2(0.0, px.y) * 0.5).rgb + texture(sTD2DInputs[1], b - vec2(0.0, px.y) * 0.5).rgb) * 0.25;
	float l = max(prev.r, max(prev.g, prev.b));
	prev = mix(prev, uFbTint.rgb * l, uFbTint.a);
	prev *= uFeedback.x * uFeedback.w;
	vec3 cur = texture(sTD2DInputs[0], uv).rgb;
	vec3 c = max(cur, prev);
	fragColor = TDOutputSwizzle(vec4(min(c, vec3(8.0)), 1.0));
}
