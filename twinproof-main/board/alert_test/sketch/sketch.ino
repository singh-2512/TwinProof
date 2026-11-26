// TwinProof alert test, stage 2: the three states on the 8x13 LED matrix.
// The Python relay (python/main.py) receives states on UDP 5006 and sends them
// here over the Bridge: Bridge.call("set_state", n).
// Status: verified on the board 2026-11-25 (all three icons and blink speeds).
// To change a drawing, edit the ICON_* arrays: 8 rows x 13 chars, '#' on, '.' off.
// Matrix calls follow App Lab's "LED Matrix Painter" example.
//
//   0 NORMAL              tick, steady
//   1 SUSPICIOUS          "!" icon, slow blink (1 s)
//   2 CONFIRMED_IMPOSTOR  "X" icon, fast blink (150 ms)
//
// RGB LEDs 3 and 4 follow: green steady, blue slow blink, red fast blink. Linux drives LEDs 1 and 2
// the same way (backend/twinproof/mcu.py).
// Only loop() writes to the matrix. The Bridge provider (separate thread)
// just stores the state, so no mutex is needed.

#include <Arduino_RouterBridge.h>
#include <Arduino_LED_Matrix.h>

const int W = 13, H = 8;

Arduino_LED_Matrix matrix;

// Icons as text so they are easy to edit. '#' = lit, '.' = off.
const char* const ICON_TICK[H] = {
    ".............",
    ".........##..",
    "........##...",
    ".#.....##....",
    "..#...##.....",
    "...#.##......",
    "....##.......",
    ".............",
};
// Turned 90 degrees left, so the "!" uses the long side: top on the left, dot on the right.
const char* const ICON_WARN[H] = {
    ".............",
    ".............",
    ".............",
    ".#######..##.",
    ".#######..##.",
    ".............",
    ".............",
    ".............",
};
const char* const ICON_X[H] = {
    "..#......#...",
    "...#....#....",
    "....#..#.....",
    ".....##......",
    ".....##......",
    "....#..#.....",
    "...#....#....",
    "..#......#...",
};

const uint8_t LIT = 7;                  // grayscale bits = 3, so brightness 0..7
uint8_t bufTick[W * H], bufWarn[W * H], bufX[W * H], bufOff[W * H];

volatile int alertState = 0;            // 0 normal, 1 suspicious, 2 confirmed impostor

void render(const char* const icon[H], uint8_t* out) {
    for (int r = 0; r < H; r++)
        for (int c = 0; c < W; c++)
            out[r * W + c] = (icon[r][c] == '#') ? LIT : 0;
}

// LED_BUILTIN is LED3 red; the next five pins are LED3 green, blue and LED4 red, green, blue. LOW = on.
void rgb(int colour) {                  // 0 red, 1 green, 2 blue, -1 off
    for (int i = 0; i < 6; i++)
        digitalWrite(LED_BUILTIN + i, (i % 3 == colour) ? LOW : HIGH);
}

void set_state(int s) {
    if (s >= 0 && s <= 2) alertState = s;
}

void setup() {
    for (int i = 0; i < 6; i++) pinMode(LED_BUILTIN + i, OUTPUT);
    rgb(-1);

    matrix.begin();
    matrix.setGrayscaleBits(3);
    matrix.clear();
    render(ICON_TICK, bufTick);
    render(ICON_WARN, bufWarn);
    render(ICON_X, bufX);
    memset(bufOff, 0, sizeof(bufOff));

    Bridge.begin();
    Bridge.provide("set_state", set_state);
}

void loop() {
    static int lastState = -1;
    static bool lastOn = false;
    static bool on = true;
    static unsigned long last = 0;

    int s = alertState;
    if (s != lastState) {               // state changed: restart the blink phase
        lastState = s;
        on = true;
        last = millis();
        lastOn = !on;                   // force a redraw below
    }

    if (s != 0) {                       // blinking states
        unsigned long period = (s == 1) ? 1000 : 150;
        if (millis() - last >= period) {
            last = millis();
            on = !on;
        }
    } else {
        on = true;                      // NORMAL: tick stays on
    }

    if (on != lastOn) {                 // draw only when something changes
        lastOn = on;
        uint8_t* img = !on ? bufOff : (s == 0 ? bufTick : (s == 1 ? bufWarn : bufX));
        matrix.draw(img);
        rgb(!on ? -1 : (s == 0 ? 1 : (s == 1 ? 2 : 0)));
    }

    delay(5);                           // don't spin flat out; leaves CPU time for the Bridge thread
}
