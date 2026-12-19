#ifndef CONFIG_H
#define CONFIG_H

// Feature flags
#define ENABLE_MICROPHONE 0

// LED current limit (FastLED estimate, excludes the ESP32). Sized for a 5V/3A USB power bank.
#define MAX_LED_MILLIAMPS 2000

// Network the board hosts when the saved WiFi can't be reached (password: 8+ chars)
#define FALLBACK_AP_SSID "PixelBoard"
#define FALLBACK_AP_PASS "pixelboard"

#endif // CONFIG_H 