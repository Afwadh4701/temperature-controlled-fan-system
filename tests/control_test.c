/* Host tests of the exact portable header used by the board. */
#include <assert.h>
#include <stdio.h>
#include "../firmware/control.h"

int main(void) {
    Fan fan = FAN_INITIAL;
    assert(fan.automatic && fan.pwm == 0);
    assert(fan_command(&fan, "STATUS"));
    assert(!fan_command(&fan, "SPEED:180"));
    const uint8_t expected[] = {0, 100, 116, 133, 150, 166, 183, 255, 255};
    for (int i = 0; i < 9; ++i) {
        fan_sample(&fan, (uint8_t)(i+23));
        assert(fan.pwm == expected[i]);
    }
    assert(fan_command(&fan, "MANUAL"));
    assert(fan_command(&fan, "SPEED:0") && fan.pwm == 0);
    assert(fan_command(&fan, "SPEED:255") && fan.pwm == 255);
    assert(fan_command(&fan, "SPEED:160"));
    fan_sample(&fan, 25);
    assert(fan.pwm == 160);
    const char *bad[] = {"", "SPEED:", "SPEED:-1", "SPEED:256", "SPEED:999999999",
                         "SPEED:45x", "THRESH:30", "THRESH:,24", "THRESH:30,",
                         "THRESH:51,24", "THRESH:22,30", "THRESH:30,30",
                         "THRESH:30,-1", "THRESH:30,20,5", "AUTO!", "STOP"};
    for (unsigned i = 0; i < sizeof bad / sizeof bad[0]; ++i) {
        assert(!fan_command(&fan, bad[i]));
        assert(!fan.automatic && fan.pwm == 160 && fan.high == 30 && fan.low == 24);
    }
    assert(fan_command(&fan, "THRESH:32,22"));
    assert(fan.pwm == 160);
    assert(fan_command(&fan, "AUTO") && fan.pwm == 130);
    assert(fan_command(&fan, "THRESH:30,24") && fan.pwm == 116);
    for (unsigned low = 0; low < 50; ++low) {
        for (unsigned high = low + 1; high <= 50; ++high) {
            int previous = 0;
            for (unsigned t = 0; t <= 50; ++t) {
                int pwm = automatic_pwm(t, low, high);
                assert(pwm >= previous && pwm <= 255);
                if (t < low) assert(pwm == 0);
                else if (t >= high) assert(pwm == 255);
                else assert(pwm >= 100 && pwm < 200);
                previous = pwm;
                putchar(pwm);
            }
        }
    }
    return 0;
}
