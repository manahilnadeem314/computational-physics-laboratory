#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

// Doppler Lobe Kerr-Blackhole — CPU renderer (C++17, standard library only)
// This is an independent C++ implementation inspired by the browser version.
// It renders an animation as numbered BMP frames; it is not a full GR solver.

namespace fs = std::filesystem;
constexpr float PI = 3.14159265358979323846f;

struct Vec2 { float x{}, y{}; };
struct Vec3 { float x{}, y{}, z{}; };

static Vec3 operator+(Vec3 a, Vec3 b) { return {a.x+b.x, a.y+b.y, a.z+b.z}; }
static Vec3 operator*(Vec3 a, float s) { return {a.x*s, a.y*s, a.z*s}; }
static Vec3 operator/(Vec3 a, float s) { return {a.x/s, a.y/s, a.z/s}; }
static Vec3& operator+=(Vec3& a, Vec3 b) { a = a+b; return a; }
static float dot(Vec3 a, Vec3 b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
static Vec3 cross(Vec3 a, Vec3 b) { return {a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x}; }
static float length(Vec3 a) { return std::sqrt(dot(a,a)); }
static Vec3 normalize(Vec3 a) { float l=length(a); return l>1e-8f ? a/l : Vec3{0,0,1}; }
static Vec3 mix(Vec3 a, Vec3 b, float t) { return a*(1.0f-t)+b*t; }
static float clampf(float x,float lo,float hi) { return std::max(lo,std::min(hi,x)); }
static float fract(float x) { return x-std::floor(x); }
static float smoothstep(float a,float b,float x) {
    if (std::abs(b-a)<1e-8f) return x<a ? 0.0f : 1.0f;
    float t=clampf((x-a)/(b-a),0.0f,1.0f); return t*t*(3.0f-2.0f*t);
}
static float sqr(float x) { return x*x; }

// Fast deterministic integer hash. It keeps the same star/ring pattern in each frame.
static uint32_t hashU32(uint32_t x) {
    x ^= x >> 16; x *= 0x7feb352du; x ^= x >> 15;
    x *= 0x846ca68bu; x ^= x >> 16; return x;
}
static float hashCell(int x,int y,uint32_t salt=0u) {
    uint32_t h=hashU32(static_cast<uint32_t>(x)*0x9e3779b9u ^
                       static_cast<uint32_t>(y)*0x85ebca6bu ^ salt);
    return static_cast<float>(h & 0x00ffffffu)/16777216.0f;
}
static float hash1(int n,uint32_t salt=0u) { return hashCell(n, n*17+13, salt); }
static float noise2D(float x,float y) {
    int ix=static_cast<int>(std::floor(x)), iy=static_cast<int>(std::floor(y));
    float fx=fract(x), fy=fract(y);
    fx=fx*fx*(3.0f-2.0f*fx); fy=fy*fy*(3.0f-2.0f*fy);
    float a=hashCell(ix,iy,11), b=hashCell(ix+1,iy,11);
    float c=hashCell(ix,iy+1,11), d=hashCell(ix+1,iy+1,11);
    return (a*(1-fx)+b*fx)*(1-fy)+(c*(1-fx)+d*fx)*fy;
}

static Vec3 thermal4(float t) {
    t=clampf(t,0,1);
    const Vec3 red{0.76f,0.10f,0.02f}, amber{0.98f,0.42f,0.04f};
    const Vec3 yellow{1.00f,0.81f,0.22f}, white{1.00f,0.98f,0.92f};
    if(t<0.34f) return mix(red,amber,smoothstep(0,0.34f,t));
    if(t<0.72f) return mix(amber,yellow,smoothstep(0.34f,0.72f,t));
    return mix(yellow,white,smoothstep(0.72f,1.0f,t));
}
static Vec3 brightRedRamp(float t) {
    t=clampf(t,0,1);
    const Vec3 c0{0.40f,0.012f,0.008f}, c1{0.84f,0.045f,0.018f};
    const Vec3 c2{1.00f,0.115f,0.042f}, c3{1.00f,0.245f,0.115f};
    if(t<0.32f) return mix(c0,c1,smoothstep(0,0.32f,t));
    if(t<0.68f) return mix(c1,c2,smoothstep(0.32f,0.68f,t));
    return mix(c2,c3,smoothstep(0.68f,1.0f,t));
}
static Vec3 warmAmberRamp(float t) {
    t=clampf(t,0,1);
    const Vec3 c0{0.56f,0.165f,0.012f}, c1{0.92f,0.365f,0.025f};
    const Vec3 c2{1.00f,0.540f,0.065f}, c3{1.00f,0.680f,0.140f};
    if(t<0.35f) return mix(c0,c1,smoothstep(0,0.35f,t));
    if(t<0.72f) return mix(c1,c2,smoothstep(0.35f,0.72f,t));
    return mix(c2,c3,smoothstep(0.72f,1.0f,t));
}

static float computeProgradeISCO(float a) {
    a=clampf(a,0.0f,0.995f);
    float oneMinusA2=std::max(0.0001f,1.0f-a*a);
    float cbrt1=std::cbrt(1.0f+a)+std::cbrt(1.0f-a);
    float z1=1.0f+std::cbrt(oneMinusA2)*cbrt1;
    float z2=std::sqrt(3.0f*a*a+z1*z1);
    float under=(3.0f-z1)*(3.0f+z1+2.0f*z2);
    float risco=3.0f+z2-std::sqrt(std::max(0.0f,under));
    return clampf(risco,1.24f,6.0f);
}

struct Settings {
    int width=480, height=270, frames=48, fps=24;
    float spin=0.92f, jetPower=0.0f, amberMix=0.62f, lobeIntensity=1.25f;
    float distance=11.2f, inclinationDeg=85.0f;
    fs::path output="frames";
};

static Vec3 sampleStarfield(Vec3 rayDir,float time) {
    Vec3 d=normalize(rayDir);
    float u=std::atan2(d.z,d.x)*(1.0f/(2.0f*PI))+0.5f;
    float v=std::asin(clampf(d.y,-1.0f,1.0f))*(1.0f/PI)+0.5f;
    float gx=u*260.0f, gy=v*130.0f;
    int cx=static_cast<int>(std::floor(gx)), cy=static_cast<int>(std::floor(gy));
    float lx=fract(gx), ly=fract(gy);
    float seed=hashCell(cx,cy,31);
    if(seed<0.89f) return {0,0,0};
    float ox=hashCell(cx+11,cy+3,41), oy=hashCell(cx+41,cy+17,59);
    float dx=(lx-ox)*0.92f, dy=ly-oy;
    float radius=0.045f+0.070f*hashCell(cx+9,cy+2,71);
    float r2=dx*dx+dy*dy;
    float core=std::exp(-r2/std::max(1e-5f,radius*radius));
    float halo=std::exp(-r2/std::max(1e-5f,radius*radius*8.0f));
    float phase=hashCell(cx+5,cy+13,83)*2.0f*PI;
    float speed=0.65f+1.25f*hashCell(cx+7,cy+19,97);
    float pulse=0.34f+0.66f*(0.5f+0.5f*std::sin(time*speed+phase));
    if(seed>0.982f) pulse=0.94f;
    float brightness=0.32f+0.90f*std::pow(hashCell(cx+2,cy+22,101),2.8f);
    float star=(core+halo*0.13f)*pulse*brightness;
    float tintMix=hashCell(cx+39,cy+4,113);
    Vec3 tint=mix(Vec3{0.76f,0.84f,1.0f},Vec3{1.0f,0.95f,0.86f},tintMix);
    float glint=0.0f;
    if(seed>0.987f) {
        float spikeV=std::exp(-sqr(dx/std::max(0.012f,radius*0.16f))-sqr(dy/std::max(0.02f,radius*4.2f)));
        float spikeH=std::exp(-sqr(dy/std::max(0.012f,radius*0.16f))-sqr(dx/std::max(0.02f,radius*4.2f)));
        glint=(spikeV+spikeH)*pulse*0.10f;
    }
    return tint*(star*0.78f+glint);
}

static Vec3 sampleDisk(Vec3 pos,float rPlus,float rISCO,float spin,float phase,float amberMix,float lobeIntensity) {
    float r=std::sqrt(pos.x*pos.x+pos.z*pos.z);
    float rInner=std::max(rPlus*1.12f,rISCO*0.94f), rOuter=rPlus*7.8f;
    if(r<rInner || r>rOuter) return {0,0,0};
    float h=std::abs(pos.y);
    float thickness=0.022f+(0.048f-0.022f)*smoothstep(rInner,rOuter,r);
    float vertMask=std::exp(-(h*h)/(2.0f*thickness*thickness));
    if(vertMask<0.015f) return {0,0,0};
    float radialNorm=clampf((r-rInner)/(rOuter-rInner),0,1);
    float edgeFade=smoothstep(0,0.032f,radialNorm)*std::pow(1.0f-radialNorm,1.16f);
    float omegaK=1.0f/(std::pow(std::max(r,rPlus*1.02f),1.5f)+spin);
    float angle=std::atan2(pos.z,pos.x);
    float phi=angle+phase*(omegaK*5.2f+0.45f);
    constexpr float NUM_RINGS=38.0f;
    float laneCoord=radialNorm*NUM_RINGS;
    float ringIdx=std::floor(laneCoord), laneFrac=fract(laneCoord);
    int ri=static_cast<int>(ringIdx);
    float seedA=hash1(ri+1,17), seedB=hash1(static_cast<int>(ringIdx*3.7f+13),23), seedC=hash1(static_cast<int>(ringIdx*7.3f+29),37);
    float spiralPhi=phi-ringIdx*(0.14f+0.06f*spin)-phase*(0.28f+0.18f*spin);
    float azimMod=0.78f+0.22f*std::cos(spiralPhi*2.0f+seedA*2.0f*PI);
    float center=0.5f+0.09f*std::sin(phase*0.85f+seedA*2.0f*PI+ringIdx*0.22f);
    float halfWidth=0.115f+(0.205f-0.115f)*seedB;
    float dCenter=std::abs(laneFrac-center);
    float ringCore=std::pow(clampf(1.0f-smoothstep(halfWidth*0.28f,halfWidth,dCenter),0,1),1.55f);
    float ringActive=0.32f+0.68f*smoothstep(0.05f,0.92f,seedC);
    float ringSignal=ringCore*ringActive;
    float parity=std::fmod(ringIdx,2.0f);
    float weaveWave=0.5f+0.5f*std::sin(ringIdx*PI+0.55f*std::sin(spiralPhi*2.0f-phase*0.95f));
    float amberBandWeight=parity<0.5f ? smoothstep(0.55f,0.95f,weaveWave)
                                     : 1.0f-smoothstep(0.05f,0.45f,weaveWave);
    float amberBlend=clampf(amberBandWeight*0.88f*amberMix,0,0.88f);
    float streamNoise=noise2D(spiralPhi*2.0f-phase*1.15f,ringIdx*0.45f);
    float streamWave=0.5f+0.5f*std::sin(spiralPhi*2.0f+streamNoise*3.2f-phase*1.45f);
    float yellowStream=smoothstep(0.42f,0.86f,streamWave)*std::exp(-sqr((radialNorm-0.24f)*3.0f))*(0.40f+0.60f*ringCore);

    Vec3 tangent=normalize(Vec3{-pos.z,0,pos.x});
    Vec3 toCam{0,0.10f,1};
    float beta=clampf(omegaK*r*0.62f,0,0.82f);
    float gamma=1.0f/std::sqrt(std::max(0.12f,1.0f-beta*beta));
    float cosTheta=clampf(dot(tangent,normalize(toCam)),-1,1);
    float gravRedshift=std::sqrt(clampf(1.0f-(rPlus*0.92f)/std::max(r,rPlus*1.02f),0.15f,1.0f));
    float dopplerFactor=clampf(1.0f/(gamma*(1.0f-beta*cosTheta)),0.32f,2.55f);
    float gFactor=std::pow(dopplerFactor*gravRedshift,1.42f);
    float orbitalLobeShift=0.14f*std::sin(phase*0.85f);
    float rightSideMask=smoothstep(-0.22f+orbitalLobeShift,0.74f+orbitalLobeShift,pos.x/std::max(r,0.001f));
    float innerMidRadial=std::exp(-sqr((radialNorm-(0.28f+0.04f*std::cos(phase*0.7f)))*2.35f));
    float lobeFlow=0.74f+0.26f*std::cos(spiralPhi*2.0f-phase*1.05f);
    float dopplerLobe=rightSideMask*innerMidRadial*lobeFlow*lobeIntensity;
    float leftTaper=0.58f+(1.38f-0.58f)*smoothstep(-0.95f,0.85f,pos.x/std::max(r,0.001f));
    float toneCoord=clampf(0.22f+(1-radialNorm)*0.34f+ringSignal*0.22f+yellowStream*0.34f+(gFactor-1)*0.24f+dopplerLobe*0.38f,0,1);
    Vec3 base=mix(brightRedRamp(toneCoord),warmAmberRamp(clampf(toneCoord+0.12f,0,1)),amberBlend);
    float lobeThermalMix=clampf((dopplerLobe+yellowStream*0.65f)*(0.48f+0.52f*ringCore),0,0.94f);
    Vec3 thermal=thermal4(clampf(0.66f+dopplerLobe*0.32f+yellowStream*0.22f+ringCore*0.12f,0,1));
    Vec3 shaded=mix(base,thermal,lobeThermalMix);

    // Moving specular-like sheen; artistic surface treatment, not a radiative-transfer solution.
    float shineWave=std::max(0.0f,std::cos(spiralPhi*1.28f+0.48f*std::sin(radialNorm*9.0f-phase*0.62f)));
    float shineHalo=std::pow(shineWave,8.0f), shineCore=std::pow(shineWave,30.0f);
    float shineMask=std::exp(-sqr((radialNorm-0.30f)*3.4f))*(0.38f+0.62f*ringCore);
    float specularShine=shineMask*(0.24f*shineHalo+0.76f*shineCore)*(0.32f+0.68f*clampf(dopplerLobe,0,1));
    shaded=mix(shaded,Vec3{1.0f,0.99f,0.94f},clampf(specularShine*0.82f,0,0.88f));
    float lobeStructure=0.45f+(1.0f-0.45f)*std::pow(clampf(ringCore*0.82f+0.18f,0,1),1.15f);
    float intensity=(ringSignal*1.65f*leftTaper+dopplerLobe*1.25f*lobeStructure+yellowStream*0.85f+specularShine*0.72f)*azimMod*edgeFade*vertMask*gFactor;
    return shaded*(intensity*1.72f);
}

static Vec3 sampleJets(Vec3 pos,float rPlus,float time,float power,float amberMix) {
    if(power<=0.001f) return {0,0,0};
    float ay=std::abs(pos.y), yMin=rPlus*1.02f, yMax=rPlus*11.5f;
    if(ay<yMin || ay>yMax) return {0,0,0};
    float radial=std::sqrt(pos.x*pos.x+pos.z*pos.z);
    float coreRadius=rPlus*0.44f, sheathRadius=rPlus*0.88f;
    float core=std::exp(-(radial*radial)/(2.0f*coreRadius*coreRadius));
    float sheath=std::exp(-(radial*radial)/(2.0f*sheathRadius*sheathRadius));
    float yn=clampf((ay-yMin)/(yMax-yMin),0,1);
    float longFade=smoothstep(0,0.06f,yn)*std::pow(1.0f-yn,1.15f);
    float sign=pos.y>=0?1.0f:-1.0f;
    float flowY=pos.y-sign*time*5.8f;
    float cellY=std::floor(flowY*18.0f), fracY=fract(flowY*18.0f);
    int cx=static_cast<int>(std::floor(pos.x*34.0f)), cz=static_cast<int>(std::floor(pos.z*34.0f));
    float g0=hashCell(cx,static_cast<int>(cellY)+cz,131);
    float g1=hashCell(cx,static_cast<int>(cellY)+1+cz,131);
    float grain=g0*(1-smoothstep(0,1,fracY))+g1*smoothstep(0,1,fracY);
    float streak=noise2D(pos.x*14.0f+sign*3.1f,flowY*4.8f);
    float plasma=0.50f+1.00f*(grain*0.55f+streak*0.45f);
    float flare=std::exp(-sqr((ay-rPlus*1.05f)/(rPlus*0.16f)))*std::exp(-sqr(radial/(rPlus*1.25f)))*1.35f;
    float tone=clampf(0.38f+core*0.44f+flare*0.28f-yn*0.20f,0,1);
    Vec3 jet=mix(brightRedRamp(tone),warmAmberRamp(clampf(tone+0.10f,0,1)),0.35f*amberMix);
    float strength=(core*1.35f+sheath*0.45f+flare)*longFade*plasma*power;
    return jet*(strength*1.65f);
}

struct Camera { Vec3 right,up,forward,origin; };
static Camera makeCamera(float yaw,float pitch,float distance) {
    Vec3 forward=normalize(Vec3{std::sin(yaw)*std::cos(pitch),std::sin(pitch),std::cos(yaw)*std::cos(pitch)});
    Vec3 right=normalize(cross(Vec3{0,1,0},forward));
    Vec3 up=cross(forward,right);
    return {right,up,forward,forward*distance};
}

static Vec3 renderPixel(int px,int py,const Settings& s,float time) {
    float minDim=static_cast<float>(std::min(s.width,s.height));
    float ux=(static_cast<float>(px)+0.5f-static_cast<float>(s.width)*0.5f)/minDim;
    float uy=(static_cast<float>(s.height)*0.5f-static_cast<float>(py)-0.5f)/minDim;
    float spin=s.spin;
    float rPlus=1.0f+std::sqrt(std::max(0.0001f,1.0f-spin*spin));
    float rISCO=computeProgradeISCO(spin);
    float diskPhase=time*(2.25f+2.25f*spin);
    float precession=std::sin(time*0.55f)*0.065f;
    float yaw=time*0.24f+precession;
    float pitch=(90.0f-s.inclinationDeg)*PI/180.0f;
    Camera cam=makeCamera(yaw,pitch,s.distance);
    Vec3 ro=cam.origin;
    Vec3 rd=normalize(cam.right*(ux*1.65f)+cam.up*(uy*1.65f)+cam.forward*(-1.65f));
    Vec3 pos=ro, dir=rd, accum{0,0,0};
    float trans=1.0f;
    bool absorbed=false;
    for(int i=0;i<300;++i) {
        float r=length(pos);
        if(r<=rPlus*1.01f) { absorbed=true; break; }
        if(r>32.0f) break;
        float dt=clampf(r*0.044f,0.011f,0.28f);
        Vec3 L=cross(pos,dir);
        float L2=dot(L,L);
        Vec3 grav=pos*(-1.5f*rPlus*L2/std::pow(std::max(r,0.35f),5.0f));
        Vec3 dragDir=cross(Vec3{0,1,0},pos);
        float dragMag=(0.42f*spin*rPlus)/std::pow(std::max(r,rPlus*0.9f),3.0f);
        Vec3 drag=dragDir*dragMag;
        dir=normalize(dir+(grav+drag)*dt);
        pos+=dir*dt;
        Vec3 emit=sampleDisk(pos,rPlus,rISCO,spin,diskPhase,s.amberMix,s.lobeIntensity)
                 +sampleJets(pos,rPlus,time,s.jetPower,s.amberMix);
        float density=length(emit)*dt*1.35f;
        float stepTrans=std::exp(-density);
        accum+=emit*(trans*dt*2.15f);
        trans*=stepTrans;
        if(trans<0.01f) break;
    }
    if(!absorbed) accum+=sampleStarfield(dir,time)*trans;
    if(!absorbed) {
        float b=length(cross(ro,rd));
        float critB=(5.196f+(4.45f-5.196f)*spin)*(rPlus/2.0f);
        float photon=std::exp(-sqr((b-critB)/0.040f));
        Vec3 ringTone=mix(thermal4(0.88f),brightRedRamp(0.95f),0.35f*(1.0f-s.amberMix));
        accum+=ringTone*(trans*photon*1.55f);
    }
    if(absorbed) accum=accum*0.12f;
    accum.x=clampf(accum.x,0,4.2f); accum.y=clampf(accum.y,0,4.2f); accum.z=clampf(accum.z,0,4.2f);
    Vec3 denom=Vec3{1,1,1}+accum*0.42f;
    accum={accum.x/denom.x,accum.y/denom.y,accum.z/denom.z};
    accum={std::pow(std::max(0.0f,accum.x),1.0f/2.2f),
           std::pow(std::max(0.0f,accum.y),1.0f/2.2f),
           std::pow(std::max(0.0f,accum.z),1.0f/2.2f)};
    return accum;
}

static void writeBMP(const fs::path& path,int width,int height,const std::vector<uint8_t>& rgb) {
    const uint32_t rowBytes=static_cast<uint32_t>(width)*3u;
    const uint32_t stride=(rowBytes+3u)&~3u;
    const uint32_t dataSize=stride*static_cast<uint32_t>(height);
    std::ofstream out(path,std::ios::binary);
    if(!out) throw std::runtime_error("Could not open output file: "+path.string());
    auto put16=[&](uint16_t v){ out.put(static_cast<char>(v&255)); out.put(static_cast<char>((v>>8)&255)); };
    auto put32=[&](uint32_t v){ put16(static_cast<uint16_t>(v&65535)); put16(static_cast<uint16_t>(v>>16)); };
    out.put('B'); out.put('M'); put32(54u+dataSize); put16(0); put16(0); put32(54);
    put32(40); put32(static_cast<uint32_t>(width)); put32(static_cast<uint32_t>(height));
    put16(1); put16(24); put32(0); put32(dataSize); put32(2835); put32(2835); put32(0); put32(0);
    std::vector<char> row(stride,0);
    for(int y=height-1;y>=0;--y) {
        for(int x=0;x<width;++x) {
            size_t idx=(static_cast<size_t>(y)*width+x)*3;
            row[x*3+0]=static_cast<char>(rgb[idx+2]);
            row[x*3+1]=static_cast<char>(rgb[idx+1]);
            row[x*3+2]=static_cast<char>(rgb[idx+0]);
        }
        out.write(row.data(),static_cast<std::streamsize>(row.size()));
    }
}

static int toByte(float v) { return static_cast<int>(std::lround(clampf(v,0,1)*255.0f)); }
static void printUsage() {
    std::cout << "Doppler Lobe Kerr-Blackhole — C++ CPU renderer\n"
              << "Options: --width N --height N --frames N --fps N --spin A --jet P\n"
              << "        --amber MIX --lobe INTENSITY --inclination DEG --output FOLDER\n"
              << "Example: doppler_kerr.exe --width 480 --height 270 --frames 48 --fps 24 --output frames\n";
}
static Settings parseArgs(int argc,char** argv) {
    Settings s;
    for(int i=1;i<argc;++i) {
        std::string a=argv[i];
        if(a=="--help" || a=="-h") { printUsage(); std::exit(0); }
        if(i+1>=argc) throw std::runtime_error("Missing value after "+a);
        std::string v=argv[++i];
        if(a=="--width") s.width=std::stoi(v);
        else if(a=="--height") s.height=std::stoi(v);
        else if(a=="--frames") s.frames=std::stoi(v);
        else if(a=="--fps") s.fps=std::stoi(v);
        else if(a=="--spin") s.spin=std::stof(v);
        else if(a=="--jet") s.jetPower=std::stof(v);
        else if(a=="--amber") s.amberMix=std::stof(v);
        else if(a=="--lobe") s.lobeIntensity=std::stof(v);
        else if(a=="--inclination") s.inclinationDeg=std::stof(v);
        else if(a=="--output") s.output=v;
        else throw std::runtime_error("Unknown option: "+a);
    }
    if(s.width<80 || s.width>1920 || s.height<60 || s.height>1080) throw std::runtime_error("Resolution must be between 80x60 and 1920x1080.");
    if(s.frames<1 || s.frames>600) throw std::runtime_error("Frames must be between 1 and 600.");
    if(s.fps<1 || s.fps>120) throw std::runtime_error("FPS must be between 1 and 120.");
    if(s.spin<0 || s.spin>0.995f) throw std::runtime_error("Spin must be between 0 and 0.995.");
    if(s.jetPower<0 || s.jetPower>1.5f) throw std::runtime_error("Jet power must be between 0 and 1.5.");
    if(s.amberMix<0 || s.amberMix>1) throw std::runtime_error("Amber mix must be between 0 and 1.");
    if(s.lobeIntensity<0 || s.lobeIntensity>2) throw std::runtime_error("Lobe intensity must be between 0 and 2.");
    if(s.inclinationDeg<65 || s.inclinationDeg>90) throw std::runtime_error("Inclination must be between 65 and 90 degrees.");
    return s;
}

int main(int argc,char** argv) {
    try {
        Settings s=parseArgs(argc,argv);
        fs::create_directories(s.output);
        std::cout << "Doppler Lobe Kerr-Blackhole — C++ CPU renderer\n"
                  << "Resolution: " << s.width << " x " << s.height << "\n"
                  << "Frames: " << s.frames << " at " << s.fps << " fps\n"
                  << "Spin a/M: " << s.spin << " | Jet power: " << s.jetPower << "\n"
                  << "Amber mix: " << s.amberMix << " | Doppler lobe: " << s.lobeIntensity << "\n"
                  << "Rendering to: " << fs::absolute(s.output).string() << "\n";
        std::vector<uint8_t> pixels(static_cast<size_t>(s.width)*s.height*3);
        for(int frame=0;frame<s.frames;++frame) {
            float time=static_cast<float>(frame)/static_cast<float>(s.fps);
            for(int y=0;y<s.height;++y) {
                for(int x=0;x<s.width;++x) {
                    Vec3 c=renderPixel(x,y,s,time);
                    size_t idx=(static_cast<size_t>(y)*s.width+x)*3;
                    pixels[idx]=static_cast<uint8_t>(toByte(c.x));
                    pixels[idx+1]=static_cast<uint8_t>(toByte(c.y));
                    pixels[idx+2]=static_cast<uint8_t>(toByte(c.z));
                }
            }
            std::ostringstream name;
            name << "frame_" << std::setw(4) << std::setfill('0') << frame << ".bmp";
            writeBMP(s.output/name.str(),s.width,s.height,pixels);
            if(frame==0) writeBMP(s.output/"preview.bmp",s.width,s.height,pixels);
            std::cout << "\rRendered frame " << (frame+1) << "/" << s.frames << std::flush;
        }
        std::ofstream meta(s.output/"render-info.txt");
        meta << "Doppler Lobe Kerr-Blackhole — C++ CPU render\n"
             << "Resolution: " << s.width << "x" << s.height << "\n"
             << "Frames: " << s.frames << "\nFPS: " << s.fps << "\n"
             << "Spin parameter a/M: " << s.spin << "\nJet power: " << s.jetPower << "\n"
             << "Amber mix: " << s.amberMix << "\nDoppler lobe intensity: " << s.lobeIntensity << "\n"
             << "Inclination: " << s.inclinationDeg << " degrees\n"
             << "Model: illustrative weak-field ray deflection plus a heuristic frame-dragging term;\n"
             << "procedural emissivity for a thin accretion disk and optional polar jets.\n"
             << "This is not an exact Kerr null-geodesic or GRMHD simulation.\n";
        std::cout << "\nComplete. Preview: " << (s.output/"preview.bmp").string() << "\n";
        return 0;
    } catch(const std::exception& e) {
        std::cerr << "Error: " << e.what() << "\n";
        printUsage();
        return 1;
    }
}
