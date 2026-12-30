// Rigel — Blue Supergiant Field Study (C++17 edition)
//
// Dependency-free SVG renderer for a procedural snapshot of the Rigel study.
// Build: g++ -std=c++17 -O2 cpp/rigel_field_study.cpp -o rigel_study
// Run:   ./rigel_study --time 12 --speed 1.0 --yaw 0.2 --zoom 1.0 --output rigel.svg
//
// Unlike the HTML and Python versions, this C++ edition exports a static SVG
// frame rather than providing a live GUI. Change --time to render another frame.
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <string>
using namespace std;
constexpr double PI=3.14159265358979323846;
int main(int argc,char**argv){
 double time=0,speed=1,yaw=.2,zoom=1; bool label=true;
 string output="rigel_field_study.svg";
 for(int i=1;i<argc;i++){
  string k=argv[i]; if(k=="--no-label"){label=false;continue;}
  if(i+1>=argc)break; string v=argv[++i];
  if(k=="--time")time=stod(v); else if(k=="--speed")speed=stod(v);
  else if(k=="--yaw")yaw=stod(v); else if(k=="--zoom")zoom=stod(v);
  else if(k=="--output")output=v;
 }
 speed=clamp(speed,.2,2.5); zoom=clamp(zoom,.65,1.8);
 const int W=1200,H=760; const double cx=430,cy=385,r=190*zoom;
 ofstream s(output); if(!s){cerr<<"Could not create "<<output<<"\n";return 1;}
 s<<"<svg xmlns=\"http://www.w3.org/2000/svg\" width=\""<<W<<"\" height=\""<<H<<"\" viewBox=\"0 0 "<<W<<" "<<H<<"\">\n";
 s<<"<defs><radialGradient id=\"halo\"><stop offset=\"0\" stop-color=\"#22d3ee\" stop-opacity=\".26\"/><stop offset=\"1\" stop-color=\"#050811\" stop-opacity=\"0\"/></radialGradient>"
  <<"<radialGradient id=\"star\"><stop offset=\"0\" stop-color=\"#a5f3fc\"/><stop offset=\".42\" stop-color=\"#22d3ee\"/><stop offset=\".78\" stop-color=\"#0284c7\"/><stop offset=\"1\" stop-color=\"#082f65\"/></radialGradient>"
  <<"<clipPath id=\"disk\"><circle cx=\""<<cx<<"\" cy=\""<<cy<<"\" r=\""<<r<<"\"/></clipPath></defs>\n";
 s<<"<rect width=\"100%\" height=\"100%\" fill=\"#050811\"/><circle cx=\""<<cx<<"\" cy=\""<<cy<<"\" r=\""<<r*1.55<<"\" fill=\"url(#halo)\"/>\n";
 mt19937 gen(42); uniform_real_distribution<double> ux(0,W),uy(0,H),u(0,1);
 for(int i=0;i<950;i++){double x=ux(gen),y=uy(gen);double z=.7+u(gen)*1.3;
  s<<"<circle cx=\""<<x<<"\" cy=\""<<y<<"\" r=\""<<z<<"\" fill=\""<<(i%3?"#c5e7ff":"#e8f5ff")<<"\" opacity=\".78\"/>";}
 s<<"<circle cx=\""<<cx<<"\" cy=\""<<cy<<"\" r=\""<<r*1.05<<"\" fill=\"none\" stroke=\"#075985\" stroke-width=\"14\" opacity=\".2\"/>"
  <<"<circle cx=\""<<cx<<"\" cy=\""<<cy<<"\" r=\""<<r*1.025<<"\" fill=\"none\" stroke=\"#67e8f9\" stroke-width=\"4\" opacity=\".85\"/>"
  <<"<circle cx=\""<<cx<<"\" cy=\""<<cy<<"\" r=\""<<r<<"\" fill=\"url(#star)\" stroke=\"#bae6fd\" stroke-width=\"1\"/>\n";
 s<<"<g clip-path=\"url(#disk)\">\n";
 for(int i=0;i<180;i++){
  double a=i*2.39996+time*.10*speed+yaw;
  double rr=r*sqrt(double((i*37)%181)/181.0);
  double x=cx+cos(a)*rr,y=cy+sin(a)*rr*.91;
  double size=r*(.025+(i%6)*.008);
  string color=(i%5<2)?"#1d4ed8":(i%5<4)?"#22d3ee":"#a5f3fc";
  s<<"<ellipse cx=\""<<x<<"\" cy=\""<<y<<"\" rx=\""<<size<<"\" ry=\""<<size*.65<<"\" fill=\""<<color<<"\" opacity=\".48\"/>\n";
 }
 s<<"</g><circle cx=\""<<cx<<"\" cy=\""<<cy<<"\" r=\""<<r*.985<<"\" fill=\"none\" stroke=\"#a5f3fc\" stroke-width=\"2\" opacity=\".9\"/>\n";
 if(label)s<<"<text x=\""<<cx<<"\" y=\""<<cy+r+65<<"\" text-anchor=\"middle\" fill=\"#f3efe6\" font-family=\"Montserrat,sans-serif\" font-size=\"23\" letter-spacing=\"8\">RIGEL</text>\n";
 s<<"<rect x=\"790\" y=\"32\" width=\"380\" height=\"690\" rx=\"22\" fill=\"#121622\" fill-opacity=\".88\" stroke=\"#f3efe6\" stroke-opacity=\".18\"/>"
  <<"<g font-family=\"Montserrat,sans-serif\" fill=\"#f3efe6\">"
  <<"<text x=\"825\" y=\"82\" font-size=\"27\" letter-spacing=\"6\">RIGEL</text>"
  <<"<text x=\"825\" y=\"110\" font-size=\"12\" fill=\"#b9c7d9\" letter-spacing=\"2\">BETA ORIONIS · B8 Ia SUPERGIANT</text>"
  <<"<text x=\"825\" y=\"155\" font-size=\"18\">~12,100 K</text>"
  <<"<text x=\"825\" y=\"205\" font-size=\"15\">Boiling Blue Photosphere</text>"
  <<"<text x=\"825\" y=\"238\" font-size=\"12\" fill=\"#d8d2c7\">Vast, shifting currents of royal blue</text>"
  <<"<text x=\"825\" y=\"258\" font-size=\"12\" fill=\"#d8d2c7\">and bright cyan plasma across a star</text>"
  <<"<text x=\"825\" y=\"278\" font-size=\"12\" fill=\"#d8d2c7\">nearly eighty times wider than our Sun.</text>"
  <<"<text x=\"825\" y=\"340\" font-size=\"12\" fill=\"#c5d1df\">SURFACE MOTION &amp; BREEZE</text>"
  <<"<text x=\"825\" y=\"372\" font-size=\"15\">"<<fixed<<setprecision(1)<<speed<<"x</text>"
  <<"<text x=\"825\" y=\"435\" font-size=\"11\" fill=\"#9aa8bc\">C++ SVG snapshot renderer</text>"
  <<"<text x=\"825\" y=\"458\" font-size=\"11\" fill=\"#9aa8bc\">time = "<<setprecision(2)<<time<<" s</text>"
  <<"<text x=\"825\" y=\"481\" font-size=\"11\" fill=\"#9aa8bc\">yaw = "<<yaw<<" rad</text>"
  <<"<text x=\"825\" y=\"504\" font-size=\"11\" fill=\"#9aa8bc\">zoom = "<<zoom<<"x</text>"
  <<"<text x=\"825\" y=\"570\" font-size=\"11\" fill=\"#9aa8bc\">Educational visual approximation;</text>"
  <<"<text x=\"825\" y=\"590\" font-size=\"11\" fill=\"#9aa8bc\">not a hydrodynamic stellar model.</text></g></svg>\n";
 cout<<"Wrote "<<output<<"\n";
}
