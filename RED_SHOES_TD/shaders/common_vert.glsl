// RED SHOES · 공통 버텍스 셰이더 (GLSL MAT)
// RS_UV  : TouchDesigner에서는 uv[0]
out Vert {
	vec3 uv;
	vec3 wpos;
	vec3 nrm;
} oVert;

void main()
{
	vec3 pos = TDPos();
	vec4 wp = TDDeform(pos);
	oVert.uv = RS_UV.xyz;
	oVert.wpos = wp.xyz;
	oVert.nrm = normalize(TDDeformNorm(RS_N));
	gl_Position = TDWorldToProj(wp);
}
