// __multiversion__
#include "entityVertexUtil.h"
precision highp float;
#line 10
varying vec4 light;
varying vec4 fogColor;
#ifdef RNGL_LOCAL_LIGHT
varying vec4 worldSpacePos;
varying vec4 worldSpaceNormal;
#endif
const float SCALE_SPAN = 256.0;
const float SCALE_LIMIT = 0.02;
float slotShade() {
#ifdef USE_SKINNING
	#ifdef NETEASE_SKINNING
		vec3 column = GetBoneMatForNetease(int(BONEID_0))[1].xyz;
	#elif defined(LARGE_VERTEX_SHADER_UNIFORMS)
		vec3 column = BONES[int(BONEID_0)][1].xyz;
	#else
		vec3 column = BONE[1].xyz;
	#endif
	float stretch = length(column) - 1.0;
	return abs(stretch) < SCALE_LIMIT ? max(1.0 - stretch * SCALE_SPAN, 0.0) : 1.0;
#else
	return 1.0;
#endif
}
void main() {
	POS4 entitySpacePosition, entitySpaceNormal;
	getEntitySpacePositionAndNormal(entitySpacePosition, entitySpaceNormal);
	calculateOverlayColor();
	calculateGlint();
	entityCommonVert();
	light = getLightColor(entitySpacePosition, entitySpaceNormal);
	light.rgb *= slotShade();
	uv = TEXCOORD_0;
	applyUVAnim(uv);
	calculateSpecificProcess(entitySpacePosition, entitySpaceNormal);
	POS4 projSpacePos = WORLDVIEWPROJ * entitySpacePosition;
	gl_Position = projSpacePos;
#ifdef RNGL_LOCAL_LIGHT
	worldSpacePos = WORLD * entitySpacePosition;
	worldSpaceNormal = WORLD * entitySpaceNormal;
	worldSpaceNormal.xyz = normalize(worldSpaceNormal.xyz);
#endif
	fogColor = getFogColor(projSpacePos);
}
