#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>
#include <string>
#include <vector>

struct RGB { int r, g, b; };
struct Star { double x, y, size, alpha, phase, speed; RGB colour; };

class Image {
public:
    int w, h; std::vector<RGB> p;
    Image(int W, int H): w(W), h(H), p(W*H, {0,0,0}) {}
    void pixel(int x,int y,RGB c,double a=1.0) {
        if(x<0||y<0||x>=w||y>=h) return;
        RGB &d=p[y*w+x];
        d={int(d.r*(1-a)+c.r*a),int(d.g*(1-a)+c.g*a),int(d.b*(1-a)+c.b*a)};
    }
    void disc(double cx,double cy,double r,RGB c,double a=1.0) {
        int R=int(std::ceil(r));
        for(int y=int(cy)-R;y<=int(cy)+R;++y) for(int x=int(cx)-R;x<=int(cx)+R;++x)
            if((x-cx)*(x-cx)+(y-cy)*(y-cy)<=r*r) pixel(x,y,c,a);
    }
    void line(double x0,double y0,double x1,double y1,RGB c,double a=1.0,int thick=1) {
        int n=std::max(1,int(std::hypot(x1-x0,y1-y0)*1.4));
        for(int i=0;i<=n;++i){ double t=double(i)/n; disc(x0+(x1-x0)*t,y0+(y1-y0)*t,thick*.5,c,a); }
    }
    void arc(double cx,double cy,double rx,double ry,double a0,double a1,RGB c,double alpha,int thick) {
        int n=std::max(8,int(std::abs(a1-a0)*std::max(rx,ry)*.7));
        for(int i=0;i<=n;++i){ double a=a0+(a1-a0)*i/n; disc(cx+rx*std::cos(a),cy+ry*std::sin(a),thick*.5,c,alpha); }
    }
    void save(const std::filesystem::path& path) const {
        std::ofstream f(path,std::ios::binary); f<<"P6\n"<<w<<" "<<h<<"\n255\n";
        for(auto c:p){ unsigned char b[3]={static_cast<unsigned char>(c.r),static_cast<unsigned char>(c.g),static_cast<unsigned char>(c.b)}; f.write(reinterpret_cast<char*>(b),3); }
    }
};

int main(int argc,char**argv){
    const int W=960,H=640,frames=argc>1?std::max(1,std::atoi(argv[1])):90;
    const std::filesystem::path out="output"; std::filesystem::create_directories(out);
    std::mt19937 gen(8042); std::uniform_real_distribution<double> u(0,1), sz(.6,1.8), al(.15,.52), ph(0,6.28), sp(1,4.5);
    std::vector<Star> stars; RGB palette[]={{145,205,255},{120,230,255},{255,218,145},{205,165,255},{245,245,255}};
    for(int i=0;i<190;++i) stars.push_back({u(gen),u(gen),sz(gen),al(gen),ph(gen),sp(gen),palette[i%5]});
    const double cx=W*.5,cy=H*.5,r=std::min(W,H)*.14,pi=std::acos(-1.0);
    for(int frame=0;frame<frames;++frame){
        double t=frame*.055; Image im(W,H);
        for(const auto&s:stars){ double wave=.18+.82*std::pow((1+std::sin(t*s.speed+s.phase))*.5,1.8); double x=s.x*W,y=s.y*H,dx=x-cx,dy=y-cy,d=std::hypot(dx,dy); if(d>.8*r&&d<4.5*r){double push=8*1.45*r/std::max(.9*r,d);x+=dx/std::max(1.0,d)*push;y+=dy/std::max(1.0,d)*push;} im.disc(x,y,s.size,s.colour,s.alpha*wave); }
        for(int k=14;k>=1;--k) im.arc(cx,cy,r*(1.02+k*.045),r*(1.02+k*.045)*.34,0,2*pi,{45,125,195},.055,2);
        for(int layer=0;layer<8;++layer) for(int seg=0;seg<18;++seg){ double rr=r*(1.28+layer*.175),a=t*(1.35-layer*.085)+seg*2*pi/18+layer*.22,span=2*pi/18*(.55+.12*std::sin(layer*1.7+seg)),mid=a+span/2; if(std::sin(mid)<0) im.arc(cx,cy,rr,rr*.34,a,a+span,layer<2?RGB{145,224,255}:RGB{50,148,255},(.25+.68*(.5+.5*std::cos(mid)))*(1-layer*.055),std::max(2,int(r*(.068-layer*.0025)))); }
        im.arc(cx,cy,r*1.24,r*1.24*.34,0,2*pi,{60,145,225},.22,7);
        im.disc(cx,cy,r,{0,0,0},1.0); im.arc(cx,cy,r*1.02,r*1.02,0,2*pi,{205,240,255},.95,3);
        for(int layer=0;layer<8;++layer) for(int seg=0;seg<18;++seg){ double rr=r*(1.28+layer*.175),a=t*(1.35-layer*.085)+seg*2*pi/18+layer*.22,span=2*pi/18*(.55+.12*std::sin(layer*1.7+seg)),mid=a+span/2; if(std::sin(mid)>=0) im.arc(cx,cy,rr,rr*.34,a,a+span,layer<2?RGB{155,224,255}:RGB{50,148,255},(.32+.65*(.5+.5*std::cos(mid)))*(1-layer*.05),std::max(2,int(r*(.072-layer*.0025)))); }
        std::ostringstream name; name<<"frame_"<<std::setw(4)<<std::setfill('0')<<frame<<".ppm"; im.save(out/name.str());
    }
    std::cout<<"Wrote "<<frames<<" frames to "<<out<<"/\n";
}
