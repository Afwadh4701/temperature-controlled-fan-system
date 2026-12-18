#ifndef FAN_CONTROL_H
#define FAN_CONTROL_H

#include <stdbool.h>
#include <stdint.h>
#include <string.h>

typedef struct {
    uint8_t low;
    uint8_t high;
    uint8_t pwm;
    bool automatic;
    bool has_sample;
    uint8_t temperature;
} Fan;

#define FAN_INITIAL {24, 30, 0, true, false, 0}

static inline uint8_t automatic_pwm(uint8_t t, uint8_t low, uint8_t high) {
    if (t < low) return 0;
    if (t >= high) return 255;
    /* Preserve the submitted firmware's integer ramp and full-output step. */
    return (uint8_t)(100U + 100U * (t - low) / (high - low));
}

static inline void fan_update(Fan *fan) {
    if (fan->automatic && fan->has_sample)
        fan->pwm = automatic_pwm(fan->temperature, fan->low, fan->high);
}

static inline void fan_sample(Fan *fan, uint8_t temperature) {
    fan->temperature = temperature;
    fan->has_sample = true;
    fan_update(fan);
}

/* Accept decimal digits only. Leave the caller's state intact on an error. */
static inline bool decimal_byte(const char **p, uint8_t *result) {
    uint16_t n = 0;
    if (**p < '0' || **p > '9') return false;
    do {
        n = (uint16_t)(n * 10U + (uint8_t)(**p - '0'));
        if (n > 255U) return false;
        ++*p;
    } while (**p >= '0' && **p <= '9');
    *result = (uint8_t)n;
    return true;
}

static inline bool fan_command(Fan *fan, const char *line) {
    if (!strcmp(line, "STATUS")) return true;
    if (!strcmp(line, "AUTO")) {
        fan->automatic = true;
        if (!fan->has_sample) fan->pwm = 0;
    } else if (!strcmp(line, "MANUAL")) {
        fan->automatic = false;
    } else if (!strncmp(line, "SPEED:", 6)) {
        const char *p = line + 6;
        uint8_t pwm;
        if (fan->automatic || !decimal_byte(&p, &pwm) || *p) return false;
        fan->pwm = pwm;
    } else if (!strncmp(line, "THRESH:", 7)) {
        const char *p = line + 7;
        uint8_t high, low;
        if (!decimal_byte(&p, &high) || *p != ',') return false;
        ++p;
        if (!decimal_byte(&p, &low) || *p || high > 50 || low >= high) return false;
        fan->low = low;
        fan->high = high;
    } else {
        return false;
    }
    fan_update(fan);
    return true;
}

#endif
