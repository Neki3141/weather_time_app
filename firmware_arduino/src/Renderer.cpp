#include "Renderer.h"

Renderer::Renderer(U8G2& g) : g_(g) {}

void Renderer::setTwoPlaces(bool twoPlaces) { twoPlaces_ = twoPlaces; }

bool Renderer::twoPlaces() const { return twoPlaces_; }

Layout& Renderer::active() {
    if (twoPlaces_) return twoPlace_;
    return onePlace_;
}

void Renderer::splash(const char* msg) {
    g_.setFont(u8g2_font_6x10_tr);
    g_.setFontPosTop();
    const int16_t x = (128 - g_.getStrWidth(msg)) / 2;
    g_.firstPage();
    do {
        g_.drawStr(x, 28, msg);
    } while (g_.nextPage());
}

void Renderer::draw(const Frame& f) {
    Layout& layout = active();
    g_.setFontPosTop();
    g_.setFontMode(1); // transparent: needed for black-on-white text in the time bar
    g_.firstPage();
    do {
        layout.draw(g_, f);
    } while (g_.nextPage());
}
