// Sirius Star System — C++17 command-line SVG snapshot renderer.
// Build: g++ -std=c++17 -O2 sirius_star_system.cpp -o sirius_star_system
// Run: ./sirius_star_system [angle_radians] [glow_scale] [show_companion:0|1]
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iostream>

int main(int argc, char** argv) {
    double angle = argc > 1 ? std::atof(argv[1]) : 0.65;
    double glow = argc > 2 ? std::atof(argv[2]) : 1.0;
    bool companion = argc > 3 ? std::atoi(argv[3]) != 0 : true;
    glow = std::max(0.2, std::min(2.0, glow));
    const int W = 1000, H = 700;
    const double ax = 470, ay = 365, r = 175;
    const double bx = ax + std::cos(angle) * r, by = ay + std::sin(angle) * r * .58;
    std::ofstream out("sirius_snapshot.svg");
    if (!out) { std::cerr << "Could not create SVG output.\n"; return 1; }

    out << R"SVG(<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="700" viewBox="0 0 1000 700">
<rect width="100%" height="100%" fill="#000"/>
)SVG";
    for (int i = 0; i < 260; ++i) {
        unsigned x = (i * 197 + 31) % W, y = (i * 131 + 17) % H;
        out << "<circle cx=\"" << x << "\" cy=\"" << y << "\" r=\""
            << (i % 3 == 0 ? 1.5 : 0.8) << "\" fill=\"#9db9d5\" opacity=\".75\"/>\n";
    }
    out << "<ellipse cx=\"" << ax << "\" cy=\"" << ay << "\" rx=\"" << r*1.08
        << "\" ry=\"" << r*.58 << "\" fill=\"none\" stroke=\"#26394c\" stroke-dasharray=\"4 8\"/>\n";
    out << "<circle cx=\"" << ax << "\" cy=\"" << ay << "\" r=\"" << 35*glow
        << "\" fill=\"#164c83\" opacity=\".32\"/>\n";
    out << "<circle cx=\"" << ax << "\" cy=\"" << ay
        << "\" r=\"15\" fill=\"#b9e7ff\" stroke=\"#e5f7ff\" stroke-width=\"2\"/>\n";
    out << "<path d=\"M " << ax-43*glow << " " << ay << " L " << ax+43*glow << " " << ay
        << " M " << ax << " " << ay-43*glow << " L " << ax << " " << ay+43*glow
        << "\" stroke=\"#8ccfff\" stroke-width=\"2\"/>\n";
    if (companion) {
        out << "<circle cx=\"" << bx << "\" cy=\"" << by << "\" r=\"15\" fill=\"#657caa\" opacity=\".35\"/>\n";
        out << "<circle cx=\"" << bx << "\" cy=\"" << by << "\" r=\"5\" fill=\"#f1f4ff\"/>\n";
        out << "<text x=\"" << bx+10 << "\" y=\"" << by-12 << "\" fill=\"#cbd5e1\" font-size=\"12\">Sirius B</text>\n";
    }
    out << "<text x=\"" << ax+24 << "\" y=\"" << ay+35 << "\" fill=\"#b8dfff\" font-size=\"13\">Sirius A</text>\n";
    out << R"SVG(<text x="24" y="42" fill="#eef6ff" font-size="27" font-family="sans-serif">Sirius</text>
<text x="24" y="65" fill="#888" font-size="12">Observed from Earth · ~8.6 ly</text>
<text x="24" y="670" fill="#64748b" font-size="11">Illustrative educational snapshot · not to scale</text>
</svg>
)SVG";
    std::cout << "Wrote sirius_snapshot.svg\n";
}
