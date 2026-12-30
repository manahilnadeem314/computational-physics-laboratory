uniform float uTime;
uniform float uHoodIntensity;
uniform float uBandContrast;
uniform float uGrainIntensity;
uniform float uSpotIntensity;
uniform vec3 uSunDir;

varying vec3 vLocalPos;
varying vec3 vWorldNormal;
varying vec3 vWorldPos;

float hash31(vec3 p) {
  p = fract(p * vec3(443.8975, 397.2973, 491.1871));
  p += dot(p, p.yxz + 19.19);
  return fract((p.x + p.y) * p.z);
}

float noise3D(vec3 p) {
  vec3 i = floor(p);
  vec3 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);

  float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
  float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
  float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
  float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
  float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
  float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
  float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
  float n111 = hash31(i + vec3(1.0, 1.0, 1.0));

  float nx00 = mix(n000, n100, f.x);
  float nx10 = mix(n010, n110, f.x);
  float nx01 = mix(n001, n101, f.x);
  float nx11 = mix(n011, n111, f.x);

  float nxy0 = mix(nx00, nx10, f.y);
  float nxy1 = mix(nx01, nx11, f.y);

  return mix(nxy0, nxy1, f.z);
}

float fbm(vec3 p) {
  float val = 0.0;
  float amp = 0.5;
  for (int i = 0; i < 4; i++) {
    val += amp * noise3D(p);
    p = p * 2.15 + vec3(13.1, 7.7, 5.3);
    amp *= 0.5;
  }
  return val;
}

void main() {
  vec3 nPos = normalize(vLocalPos);
  vec3 viewDir = normalize(cameraPosition - vWorldPos);
  vec3 wNorm = normalize(vWorldNormal);

  float lat = nPos.y;
  float lon = atan(nPos.x, nPos.z);

  float zonalWave = sin(lon * 3.0 + uTime * 0.25) * 0.012
                  + sin(lon * 7.0 - uTime * 0.15) * 0.006
                  + (fbm(nPos * 5.0) - 0.5) * 0.018;
  float effLat = lat + zonalWave;

  vec3 deepCobalt = vec3(0.015, 0.36, 0.72);
  vec3 midAzure   = vec3(0.055, 0.54, 0.86);
  vec3 brightCyan = vec3(0.14,  0.76, 0.90);
  vec3 polarMint  = vec3(0.76,  0.97, 0.94);

  float hemiGrad = smoothstep(-0.85, 0.78, effLat);
  vec3 baseColor = mix(deepCobalt, midAzure, hemiGrad);
  baseColor = mix(baseColor, brightCyan, smoothstep(0.15, 0.85, effLat));

  float bandCenter = -0.045;
  float bandDist = abs(effLat - bandCenter);
  float mainBand = exp(-pow(bandDist / 0.042, 2.0));
  float darkTrough = exp(-pow((effLat - (bandCenter - 0.048)) / 0.032, 2.0));
  float fineInnerLine = exp(-pow((effLat - (bandCenter + 0.008)) / 0.014, 2.0));
  float secBand1 = exp(-pow((effLat - 0.28) / 0.055, 2.0)) * 0.25;
  float secBand2 = exp(-pow((effLat + 0.36) / 0.06, 2.0)) * 0.22;

  baseColor = mix(baseColor, vec3(0.24, 0.80, 0.92), clamp((mainBand * 0.48 + fineInnerLine * 0.28 + secBand1 + secBand2) * uBandContrast, 0.0, 0.85));
  baseColor -= vec3(0.03, 0.09, 0.12) * darkTrough * 0.65 * uBandContrast;

  float hoodCore = smoothstep(0.32, 0.66, effLat) * (1.0 - smoothstep(0.84, 0.985, effLat));
  float hoodLonMod = 0.88 + 0.12 * cos(lon - 0.25);
  float hoodStrength = clamp(hoodCore * hoodLonMod * uHoodIntensity, 0.0, 1.25);
  float hoodHalo = smoothstep(0.20, 0.58, effLat) * (1.0 - smoothstep(0.86, 1.0, effLat));
  baseColor = mix(baseColor, vec3(0.22, 0.86, 0.91), clamp(hoodHalo * 0.45 * uHoodIntensity, 0.0, 0.7));
  baseColor = mix(baseColor, polarMint, clamp(hoodStrength * 0.88, 0.0, 0.96));

  vec2 spotDelta = vec2((lon - 0.18) * 1.45, (effLat + 0.44) * 0.95);
  if (spotDelta.x > 3.14159 * 1.45) spotDelta.x -= 6.28318 * 1.45;
  if (spotDelta.x < -3.14159 * 1.45) spotDelta.x += 6.28318 * 1.45;
  float spotDist = length(spotDelta);
  float darkOval = exp(-pow(spotDist / 0.075, 2.2));
  float spotBrightRim = exp(-pow((spotDist - 0.085) / 0.03, 2.0)) * 0.18;
  baseColor -= vec3(0.03, 0.15, 0.24) * darkOval * 0.78 * uSpotIntensity;
  baseColor += vec3(0.06, 0.16, 0.22) * spotBrightRim * uSpotIntensity;

  float fineSpeckle = noise3D(nPos * 58.0);
  float medCloud = fbm(nPos * 16.0);
  float darkFlecks = smoothstep(0.76, 0.93, noise3D(nPos * 42.0 + vec3(4.2, 1.9, 8.1)));
  float brightFlecks = smoothstep(0.79, 0.95, noise3D(nPos * 48.0 + vec3(9.4, 3.1, 2.7)));
  float grainPattern = ((fineSpeckle - 0.5) * 0.11 + (medCloud - 0.5) * 0.09);
  baseColor += vec3(grainPattern * 0.6, grainPattern * 0.95, grainPattern * 1.05) * uGrainIntensity;
  baseColor -= vec3(0.04, 0.11, 0.14) * darkFlecks * 0.55 * uGrainIntensity;
  baseColor += vec3(0.04, 0.12, 0.14) * brightFlecks * 0.35 * uGrainIntensity;

  float ndotv = max(dot(wNorm, viewDir), 0.0);
  float ndotl = dot(wNorm, normalize(uSunDir));
  float solarLight = smoothstep(-0.65, 0.65, ndotl) * 0.32 + 0.74;
  float limbDarkening = mix(0.42, 1.04, pow(ndotv, 0.34));
  float rimGlow = pow(1.0 - ndotv, 3.6) * 0.22;

  vec3 finalColor = baseColor * solarLight * limbDarkening + vec3(0.02, 0.35, 0.52) * rimGlow;
  gl_FragColor = vec4(clamp(finalColor, 0.0, 1.0), 1.0);
}
