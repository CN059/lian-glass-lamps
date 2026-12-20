#version 120
// Screen-space tint on existing world shading. This is intentionally not an RGB
// replacement for Minecraft's light storage or a physically traced light engine.
uniform sampler2D depthTexture;
uniform mat4 inverseProjection;
uniform vec3 lightPositions[16];
uniform vec3 lightColors[16];
uniform int lightCount;
uniform float lightRadius;
uniform float colorStrength;
uniform float lightBrightness;
varying vec2 texCoord;

vec3 reconstruct(vec2 uv, float depth) {
    vec4 point = inverseProjection * vec4(uv * 2.0 - 1.0, depth * 2.0 - 1.0, 1.0);
    return point.xyz / point.w;
}

void main() {
    float depth = texture2D(depthTexture, texCoord).r;
    if (depth >= 0.999999) discard;
    vec3 point = reconstruct(texCoord, depth);
    vec3 crossNormal = cross(dFdx(point), dFdy(point));
    vec3 normal = crossNormal / max(length(crossNormal), 0.00001);
    if (dot(normal, -point) < 0.0) normal = -normal;
    vec3 weightedColor = vec3(0.0);
    float weightSum = 0.0;
    for (int i = 0; i < 16; i++) {
        if (i >= lightCount) break;
        vec3 delta = lightPositions[i] - point;
        float distanceToLight = length(delta);
        float falloff = max(0.0, 1.0 - distanceToLight / lightRadius);
        float facing = max(0.0, dot(normal, delta / max(distanceToLight, 0.001)));
        float weight = falloff * falloff * (0.2 + 0.8 * facing);
        weightedColor += lightColors[i] * weight;
        weightSum += weight;
    }
    if (weightSum <= 0.0001) discard;
    // Add colored illumination without reducing any original color channel.
    // A bounded screen blend retains texture detail without hard clipping.
    vec3 radiance = weightedColor * lightBrightness * colorStrength * 1.25;
    vec3 contribution = vec3(1.0) - exp(-radiance);
    // Fixed-function screen blending composes batches without reading scene color.
    gl_FragColor = vec4(contribution, 0.0);
}
