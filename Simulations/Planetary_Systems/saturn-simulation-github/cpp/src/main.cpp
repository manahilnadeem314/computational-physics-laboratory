#include <SFML/Graphics.hpp>
#include <cmath>
#include <cstdlib>
#include <ctime>
#include <iostream>
#include <string>
#include <vector>

struct RingParticle {
    float radius;
    float angle;
    float angularSpeed;
    float size;
    float phase;
    sf::Color baseColor;
};

struct Star {
    float x;
    float y;
    float radius;
    float phase;
    sf::Color color;
};

int main() {
    const unsigned int width = 1280;
    const unsigned int height = 800;

    sf::RenderWindow window(sf::VideoMode({width, height}), "Saturn Simulation (C++)", sf::Style::Default);
    window.setFramerateLimit(60);

    std::srand(static_cast<unsigned int>(std::time(nullptr)));

    // Starfield setup
    const int numStars = 420;
    std::vector<Star> stars;
    stars.reserve(numStars);
    for (int i = 0; i < numStars; ++i) {
        Star s;
        s.x = static_cast<float>(std::rand() % width);
        s.y = static_cast<float>(std::rand() % height);
        s.radius = 0.7f + static_cast<float>(std::rand() % 18) * 0.1f;
        s.phase = static_cast<float>(std::rand() % 628) * 0.01f;
        int tint = std::rand() % 3;
        if (tint == 0) s.color = sf::Color(200, 222, 255);
        else if (tint == 1) s.color = sf::Color(255, 240, 215);
        else s.color = sf::Color(225, 225, 235);
        stars.push_back(s);
    }

    // Keplerian ring particles
    const int numParticles = 3600;
    std::vector<RingParticle> particles;
    particles.reserve(numParticles);

    const float innerRing = 115.0f;
    const float outerRing = 310.0f;
    const float tiltRad = 26.73f * 3.14159265f / 180.0f;
    const float foreshortenY = 0.34f; // Tilted perspective ratio

    for (int i = 0; i < numParticles; ++i) {
        float t = static_cast<float>(std::rand()) / static_cast<float>(RAND_MAX);
        float r = innerRing + t * (outerRing - innerRing);

        // Leave subtle gap around Cassini division (~0.64)
        if (t > 0.61f && t < 0.67f && (std::rand() % 100) < 82) {
            continue;
        }

        RingParticle p;
        p.radius = r;
        p.angle = static_cast<float>(std::rand() % 6283) * 0.001f;
        // Keplerian differential rotation: inner rings orbit faster
        p.angularSpeed = 28.0f / std::pow(r, 1.25f);
        p.size = 1.0f + static_cast<float>(std::rand() % 22) * 0.1f;
        p.phase = static_cast<float>(std::rand() % 628) * 0.01f;

        if (t < 0.55f) {
            p.baseColor = sf::Color(238, 184, 108);
        } else if (t < 0.78f) {
            p.baseColor = sf::Color(214, 152, 86);
        } else {
            p.baseColor = sf::Color(186, 198, 212);
        }
        particles.push_back(p);
    }

    // Simulation state (Bloom and Sparkle default to 0.0 on startup)
    float ringVelocity = 1.0f;
    float planetSpin = 1.0f;
    float bloomIntensity = 0.0f;
    float sparkleIntensity = 0.0f;
    float starfieldIntensity = 1.0f;
    bool paused = false;

    std::cout << "Saturn C++ Simulation Controls:
"
              << "  [Space]  Pause / Resume
"
              << "  [Up/Down] Ring Velocity
"
              << "  [Left/Right] Planet Spin
"
              << "  [B / V]  Bloom Intensity (+/-)
"
              << "  [S / X]  Sparkle Intensity (+/-)
"
              << "  [R]      Reset parameters
";

    sf::Clock clock;
    float simTime = 0.0f;
    float spinPhase = 0.0f;

    sf::Vector2f center(static_cast<float>(width) * 0.5f, static_cast<float>(height) * 0.5f);
    const float planetRadius = 68.0f;

    while (window.isOpen()) {
        while (const std::optional event = window.pollEvent()) {
            if (event->is<sf::Event::Closed>()) {
                window.close();
            } else if (const auto* key = event->getIf<sf::Event::KeyPressed>()) {
                if (key->code == sf::Keyboard::Key::Space) {
                    paused = !paused;
                } else if (key->code == sf::Keyboard::Key::Up) {
                    ringVelocity = std::min(4.0f, ringVelocity + 0.1f);
                } else if (key->code == sf::Keyboard::Key::Down) {
                    ringVelocity = std::max(0.0f, ringVelocity - 0.1f);
                } else if (key->code == sf::Keyboard::Key::Right) {
                    planetSpin = std::min(4.0f, planetSpin + 0.1f);
                } else if (key->code == sf::Keyboard::Key::Left) {
                    planetSpin = std::max(0.0f, planetSpin - 0.1f);
                } else if (key->code == sf::Keyboard::Key::B) {
                    bloomIntensity = std::min(2.0f, bloomIntensity + 0.05f);
                } else if (key->code == sf::Keyboard::Key::V) {
                    bloomIntensity = std::max(0.0f, bloomIntensity - 0.05f);
                } else if (key->code == sf::Keyboard::Key::S) {
                    sparkleIntensity = std::min(2.5f, sparkleIntensity + 0.05f);
                } else if (key->code == sf::Keyboard::Key::X) {
                    sparkleIntensity = std::max(0.0f, sparkleIntensity - 0.05f);
                } else if (key->code == sf::Keyboard::Key::R) {
                    ringVelocity = 1.0f;
                    planetSpin = 1.0f;
                    bloomIntensity = 0.0f;
                    sparkleIntensity = 0.0f;
                    starfieldIntensity = 1.0f;
                    paused = false;
                }
            }
        }

        float dt = clock.restart().asSeconds();
        if (dt > 0.05f) dt = 0.05f;

        if (!paused) {
            simTime += dt;
            spinPhase += dt * 0.8f * planetSpin;
            for (auto& p : particles) {
                p.angle += p.angularSpeed * dt * ringVelocity;
            }
        }

        window.clear(sf::Color(5, 7, 10));

        // Draw stars
        for (const auto& s : stars) {
            float twinkle = 0.7f + 0.3f * std::sin(simTime * 2.0f + s.phase);
            float alpha = std::min(255.0f, 190.0f * twinkle * starfieldIntensity);
            sf::CircleShape dot(s.radius);
            dot.setOrigin({s.radius, s.radius});
            dot.setPosition({s.x, s.y});
            sf::Color c = s.color;
            c.a = static_cast<std::uint8_t>(alpha);
            dot.setFillColor(c);
            window.draw(dot);
        }

        const float cosT = std::cos(tiltRad);
        const float sinT = std::sin(tiltRad);

        auto drawRingHalf = [&](bool backHalf) {
            for (const auto& p : particles) {
                float lx = std::cos(p.angle) * p.radius;
                float ly = std::sin(p.angle) * p.radius * foreshortenY;
                bool isBack = (ly < 0.0f);
                if (isBack != backHalf) continue;

                // Rotate by Saturn axial tilt
                float rx = lx * cosT - ly * sinT;
                float ry = lx * sinT + ly * cosT;

                // Shadow behind planet along light vector
                float shadowFactor = 1.0f;
                if (rx < 0.0f && std::abs(ry) < planetRadius * 0.88f && std::abs(rx) < planetRadius * 2.1f) {
                    shadowFactor = 0.32f;
                }

                float glint = 0.0f;
                if (sparkleIntensity > 0.0f) {
                    float w = 0.5f + 0.5f * std::sin(simTime * 4.0f + p.phase * 6.0f);
                    glint = std::pow(w, 8.0f) * sparkleIntensity;
                }

                float rDot = p.size * (1.0f + glint * 0.5f);
                sf::CircleShape dot(rDot);
                dot.setOrigin({rDot, rDot});
                dot.setPosition({center.x + rx, center.y + ry});

                sf::Color col = p.baseColor;
                col.r = static_cast<std::uint8_t>(std::min(255.0f, col.r * shadowFactor * (1.0f + glint * 0.6f)));
                col.g = static_cast<std::uint8_t>(std::min(255.0f, col.g * shadowFactor * (1.0f + glint * 0.6f)));
                col.b = static_cast<std::uint8_t>(std::min(255.0f, col.b * shadowFactor * (1.0f + glint * 0.6f)));
                col.a = 215;
                dot.setFillColor(col);
                window.draw(dot);
            }
        };

        // Back half of rings behind planet
        drawRingHalf(true);

        // Saturn atmospheric bands
        const int numBands = 18;
        for (int i = 0; i < numBands; ++i) {
            float t = static_cast<float>(i) / static_cast<float>(numBands - 1);
            float yOffset = (t - 0.5f) * 2.0f * (planetRadius * 0.902f);
            float chordHalf = std::sqrt(std::max(0.0f, planetRadius * planetRadius - (yOffset / 0.902f) * (yOffset / 0.902f)));
            if (chordHalf <= 1.0f) continue;

            float wave = 0.5f + 0.5f * std::sin(t * 22.0f + spinPhase * 0.4f);
            sf::RectangleShape band({chordHalf * 2.0f, (planetRadius * 1.804f / numBands) + 1.0f});
            band.setOrigin({chordHalf, band.getSize().y * 0.5f});

            // Rotate band center around Saturn center
            float bx = -yOffset * sinT;
            float by = yOffset * cosT;
            band.setPosition({center.x + bx, center.y + by});
            band.setRotation(sf::radians(tiltRad));

            std::uint8_t r = static_cast<std::uint8_t>(165 + wave * 75);
            std::uint8_t g = static_cast<std::uint8_t>(120 + wave * 75);
            std::uint8_t b = static_cast<std::uint8_t>(72 + wave * 45);
            band.setFillColor(sf::Color(r, g, b));
            window.draw(band);
        }

        // Front half of rings in front of planet
        drawRingHalf(false);

        // Optional subtle bloom overlay when bloomIntensity > 0
        if (bloomIntensity > 0.001f) {
            sf::CircleShape glow(planetRadius * 1.25f);
            glow.setOrigin({planetRadius * 1.25f, planetRadius * 1.25f});
            glow.setPosition(center);
            std::uint8_t a = static_cast<std::uint8_t>(std::min(90.0f, bloomIntensity * 45.0f));
            glow.setFillColor(sf::Color(245, 200, 130, a));
            window.draw(glow);
        }

        window.display();
    }

    return 0;
}
