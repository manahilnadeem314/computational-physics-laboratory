// Photon Ring & Shadow Explorer — C++17 edition
// Builds a self-contained SVG visualization. No third-party libraries required.
// Build: g++ -std=c++17 -O2 photon_explorer.cpp -o photon_explorer
// Run:   ./photon_explorer --spin 0.92 --rays 44 --spread 9.2 --focus 0.45 --mode geodesic --output photon.svg
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>
using namespace std;
const double PI=acos(-1.0);
struct Point{double x,y;};
struct Ray{vector<Point> p; string category,color;};
struct Constants{double rp,rph,bc;};
Constants physics(double a){
 a=clamp(a,0.0,.98); double rp=1+sqrt(max(.0001,1-a*a));
 double rph=2*(1+cos((2.0/3)*acos(-a)));
 return {rp,rph,rph+a*sqrt(max(.1,3-rph))};
}
Ray trace(double y0,double spin,double start=14){
 auto q=physics(spin); double x=start,y=y0,vx=-1,vy=0;
 Ray out; out.p.push_back({x,y}); double total=0,prev=atan2(y,x),minR=hypot(x,y);
 bool captured=false,passed=false;
 auto accel=[&](double px,double py,double pvx,double pvy){
  double r2=px*px+py*py,r=sqrt(max(.04,r2)),r3=r2*r,r5=r3*r2;
  double lz=px*pvy-py*pvx,rf=(-1.5*q.rp*lz*lz)/max(.02,r5);
  double drag=(.55*spin*q.rp)/max(.08,r3);
  return Point{rf*px-drag*py,rf*py+drag*px};
 };
 for(int i=0;i<1800;i++){
  double r=hypot(x,y); minR=min(minR,r);
  if(r<=q.rp*1.015){captured=true;break;}
  if(i>2&&x*vx+y*vy>0)passed=true;
  if(passed&&r>=max(24.0,start+8))break;
  double dt=max(.015,min(.14,r*.032));
  Point k1=accel(x,y,vx,vy);
  Point k2=accel(x+.5*dt*vx,y+.5*dt*vy,vx+.5*dt*k1.x,vy+.5*dt*k1.y);
  Point k3=accel(x+.5*dt*(vx+.5*dt*k1.x),y+.5*dt*(vy+.5*dt*k1.y),vx+.5*dt*k2.x,vy+.5*dt*k2.y);
  Point k4=accel(x+dt*(vx+.5*dt*k2.x),y+dt*(vy+.5*dt*k2.y),vx+dt*k3.x,vy+dt*k3.y);
  x+=dt/6*(vx+2*(vx+.5*dt*k1.x)+2*(vx+.5*dt*k2.x)+(vx+dt*k3.x));
  y+=dt/6*(vy+2*(vy+.5*dt*k1.y)+2*(vy+.5*dt*k2.y)+(vy+dt*k3.y));
  vx+=dt/6*(k1.x+2*k2.x+2*k3.x+k4.x); vy+=dt/6*(k1.y+2*k2.y+2*k3.y+k4.y);
  double norm=hypot(vx,vy); if(norm==0)norm=1; vx/=norm;vy/=norm;
  double theta=atan2(y,x),d=theta-prev;
  if(d>PI)d-=2*PI;if(d< -PI)d+=2*PI;total+=d;prev=theta;out.p.push_back({x,y});
 }
 double turns=abs(total)/(2*PI),rel=abs(abs(y0)-q.bc)/max(.5,q.bc);
 out.category=captured?"captured":(rel<.085||turns>=.72)?"critical":(rel<.36||turns>=.34)?"strong":"weak";
 out.color=out.category=="captured"?"#ff5c7c":out.category=="critical"?"#fbbf24":out.category=="strong"?"#38bdf8":"#34d399";
 return out;
}
int main(int argc,char**argv){
 double spin=.92,spread=9.2,focus=.45;int rays=44;string mode="geodesic",file="photon_explorer.svg";
 for(int i=1;i<argc;i++){string a=argv[i];if(i+1>=argc)break;string v=argv[++i];
  if(a=="--spin")spin=stod(v);else if(a=="--spread")spread=stod(v);
  else if(a=="--focus")focus=stod(v);else if(a=="--rays")rays=stoi(v);
  else if(a=="--mode")mode=v;else if(a=="--output")file=v;
 }
 spin=clamp(spin,0.0,.98);rays=clamp(rays,16,80);auto q=physics(spin);
 const int W=1200,H=760;double cx=470,cy=380,scale=24;
 auto sx=[&](double x){return cx+x*scale;};auto sy=[&](double y){return cy-y*scale;};
 ofstream o(file);if(!o){cerr<<"Cannot write "<<file<<"\n";return 1;}
 o<<"<svg xmlns=\"http://www.w3.org/2000/svg\" width=\""<<W<<"\" height=\""<<H<<"\" viewBox=\"0 0 "<<W<<" "<<H<<"\">\n";
 o<<"<rect width=\"100%\" height=\"100%\" fill=\"#06090f\"/><g stroke=\"#172437\" stroke-width=\"1\">\n";
 for(int g=-14;g<=14;g+=2)if(g){o<<"<path d=\"M "<<sx(g)<<" 0 V "<<H<<" M 0 "<<sy(g)<<" H 940\"/>\n";}
 o<<"</g><g stroke=\"#8aa4c5\" fill=\"none\"><path d=\"M 0 "<<cy<<" H 940 M "<<cx<<" 740 V 15\"/></g>\n";
 o<<"<g fill=\"#cddff8\" font-family=\"sans-serif\" font-size=\"13\"><text x=\"900\" y=\"365\">x / M</text><text x=\"485\" y=\"28\">y / M</text></g>\n";
 auto circle=[&](double r,string color,string dash=""){o<<"<circle cx=\""<<cx<<"\" cy=\""<<cy<<"\" r=\""<<r*scale<<"\" fill=\"none\" stroke=\""<<color<<"\" stroke-width=\"2\" "<<(dash.empty()?"":"stroke-dasharray=\""+dash+"\"")<<"/>";};
 if(mode=="shadow"){
  for(int i=0;i<140;i++){double a=sin(i*12.9898)*43758.5453,b=sin(i*78.233)*19341.123;
   double x=((a-floor(a))*2-1)*10.5,y=((b-floor(b))*2-1)*10.5,r=hypot(x,y);if(r<.25)continue;
   double th=q.bc*.92,ri=.5*(r+sqrt(r*r+4*th*th));
   o<<"<circle cx=\""<<sx(x/r*ri)<<"\" cy=\""<<sy(y/r*ri)<<"\" r=\"2\" fill=\"#bae6fd\"/>";}
  circle(q.bc,"#fbbf24");circle(q.bc*1.03,"#38bdf8");
  o<<"<circle cx=\""<<cx<<"\" cy=\""<<cy<<"\" r=\""<<q.rp*scale<<"\" fill=\"#020306\" stroke=\"#93c5fd\" stroke-width=\"2\"/>";
 }else{
  int uniform=int(rays*.58),critical=rays-uniform;
  for(int i=0;i<uniform;i++){double t=double(i)/max(1,uniform-1),b=-spread+2*spread*t;Ray r=trace(b,spin);
   o<<"<polyline fill=\"none\" stroke=\""<<r.color<<"\" stroke-width=\"1.4\" points=\"";
   for(auto p:r.p)o<<sx(p.x)<<","<<sy(p.y)<<" ";o<<"\"/>";}
  double win=.06+focus*.85;int per=(critical+1)/2;
  for(int j=0;j<critical;j++){double side=j%2==0?1:-1;int idx=j/2;double u=(double(idx)/max(1,per-1))*2-1;
   Ray r=trace(side*(q.bc+u*win),spin);o<<"<polyline fill=\"none\" stroke=\""<<r.color<<"\" stroke-width=\"1.5\" points=\"";
   for(auto p:r.p)o<<sx(p.x)<<","<<sy(p.y)<<" ";o<<"\"/>";}
  circle(q.bc,"#22d3ee","6 4");circle(q.rph,"#fbbf24","6 4");
  o<<"<circle cx=\""<<cx<<"\" cy=\""<<cy<<"\" r=\""<<q.rp*scale<<"\" fill=\"#030508\" stroke=\"#93c5fd\" stroke-width=\"2\"/>";
 }
 o<<"<g fill=\"#dcecff\" font-family=\"sans-serif\"><text x=\"965\" y=\"75\" font-size=\"19\">Photon Ring &amp; Shadow Explorer</text>"
  <<"<text x=\"965\" y=\"112\" font-size=\"13\">Mode: "<<mode<<"</text>"
  <<"<text x=\"965\" y=\"145\" font-size=\"13\">Spin a/M: "<<fixed<<setprecision(2)<<spin<<"</text>"
  <<"<text x=\"965\" y=\"170\" font-size=\"13\">Horizon r+: "<<setprecision(3)<<q.rp<<" M</text>"
  <<"<text x=\"965\" y=\"195\" font-size=\"13\">Photon orbit r_ph: "<<q.rph<<" M</text>"
  <<"<text x=\"965\" y=\"220\" font-size=\"13\">Critical impact b_c: "<<q.bc<<" M</text>"
  <<"<text x=\"965\" y=\"270\" font-size=\"12\" fill=\"#9fb8d8\">Educational approximation;</text>"
  <<"<text x=\"965\" y=\"290\" font-size=\"12\" fill=\"#9fb8d8\">not a full Kerr ray tracer.</text></g></svg>\n";
 cout<<"Wrote "<<file<<"\n";
}
