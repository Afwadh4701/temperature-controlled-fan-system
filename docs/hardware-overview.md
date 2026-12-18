# Hardware overview

This is a signal map for the original bench prototype. It is based on the firmware and the Arduino Uno R3 pinout.

| Component | Signal | ATmega328P | Uno R3 |
| --- | --- | --- | --- |
| DHT11 | Sensor data | PD2 | D2 |
| L293D | Motor enable, Timer1 PWM | PB1 / OC1A | D9 |
| L293D | Direction inputs | PB2, PB3 | D10, D11 |
| 16×2 LCD with I²C backpack | SDA, SCL | PC4, PC5 | A4, A5 |
| USB serial bridge | RX, TX | PD0, PD1 | D0, D1 |

The firmware assumes a 16 MHz clock and an LCD backpack at I²C address `0x27`. It uses the integer bytes of the DHT11 reading and verifies the checksum. The original report describes separate motor and controller supplies. The photographs document that build. Verify the actual motor, driver and supply ratings before using a bench setup.

## Why the timers were separated

The submitted code selected 8-bit fast PWM on Timer1. In that mode the timer wraps at 255. The same code wrote 1,999 to its compare register for a timing interrupt. That value lies beyond the counter range, and later fan commands also changed the register.

In this revision Timer1 controls PWM on OC1A. Timer0 uses clear-on-compare mode with a 64× prescaler and a compare value of 249. The nominal tick rate is 16,000,000 / 64 / 250 = 1,000 Hz. The main loop requests a DHT11 reading every 2,000 ticks. This is a standalone AVR program. An Arduino core that also configures Timer0 would conflict with this design.

The application displays the PWM command. Measuring actual shaft speed or power savings would require additional measurements. The firmware retains the last command on a failed sensor read. It displays a warning after four consecutive failures. The LCD interface still waits for I²C hardware flags, so a stalled bus can block the main loop.

## Hardware references

- [Microchip ATmega328P data sheet, timers 0 and 1](https://ww1.microchip.com/downloads/en/DeviceDoc/Atmel-7810-Automotive-Microcontrollers-ATmega328P_Datasheet.pdf)
- [Arduino Uno R3 pinout](https://docs.arduino.cc/resources/pinouts/A000066-full-pinout.pdf)
