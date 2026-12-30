// Polaris Star System — C++17 static SVG snapshot renderer.
// Build: g++ -std=c++17 -O2 polaris_star_system.cpp -o polaris_star_system
// Run: ./polaris_star_system [pulse_phase] [pulse_scale] [show_labels:0|1]
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iostream>
int main(int argc,char**argv){
 double phase=argc>1?std::atof(argv[1]):1.0;
 double scale=argc>2?std::atof(argv[2]):1.0;
 bool labels=argc>3?std::atoi(argv[3])!=0:true;
 scale=std::max(.2,std::min(2.5,scale));
 const int W=1000,H=700; double x=470,y=370,rad=58*(1+.07*std::sin(phase));
 double bx=x-90*std::cos(phase*.45),by=y-58*std::sin(phase*.45);
 std::ofstream o("polaris_snapshot.svg"); if(!o){std::cerr<<"Cannot write SVG\n";return 1;}
 o<<R"SVG(<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="700" viewBox="0 0 1000 700">
<rect width="100%" height="100%" fill="#161712"/>
)SVG";
 for(int i=0;i<280;i++){int sx=(i*197+31)%W,sy=(i*131+17)%H;o<<"<circle cx=\""<<sx<<"\" cy=\""<<sy<<"\" r=\""<<(i%4==0?1.4:.7)<<"\" fill=\"#b4ae96\" opacity=\".7\"/>\n";}
 for(int k=8;k>=1;k--)o<<"<circle cx=\""<<x<<"\" cy=\""<<y<<"\" r=\""<<rad*(1+k*.45)<<"\" fill=\"#b49a53\" opacity=\".035\"/>\n";
 o<<"<circle cx=\""<<x<<"\" cy=\""<<y<<"\" r=\""<<rad<<"\" fill=\"#fff1bd\" stroke=\"#fff8dc\" stroke-width=\"2\"/>\n";
 o<<"<circle cx=\""<<bx<<"\" cy=\""<<by<<"\" r=\"14\" fill=\"#9a8e72\" opacity=\".4\"/><circle cx=\""<<bx<<"\" cy=\""<<by<<"\" r=\"7\" fill=\"#e9dfc3\" stroke=\"#fff\"/>\n";
 if(labels)o<<"<g fill=\"#f4f0df\" font-family=\"sans-serif\"><text x=\""<<x+rad+18<<"\" y=\""<<y+20<<"\">Polaris A</text><text x=\""<<bx-20<<"\" y=\""<<by-18<<"\">Polaris Ab</text></g>\n";
 o<<R"SVG(<text x="24" y="42" fill="#f4f5ee" font-size="27">Polaris System</text>
<text x="24" y="65" fill="#aaa99b" font-size="12">Alpha Ursae Minoris · About 447 light-years away</text>
<text x="24" y="670" fill="#9b9a8b" font-size="11">Illustrative educational snapshot · not to scale</text>
</svg>
)SVG";
 std::cout<<"Wrote polaris_snapshot.svg\n";
}
