# Hardware Overview

## Main Components

| Component | Role in the system |
| --- | --- |
| Arduino Uno R3 / ATmega328P | Main embedded controller |
| DHT11 | Temperature and humidity sensing |
| 16×2 LCD with I2C interface | Local temperature and fan-command display |
| L293D motor driver | Interfaces the MCU PWM/control signals to the DC motor |
| DC motor / fan | Cooling actuator |
| 9 V battery | Separate motor-side supply in the project prototype |
| Breadboard and jumper wires | Prototype interconnection |

## Main Connections Described by the Project

- DHT11 data line: **PD2**
- Motor enable/PWM: **PB1**
- Motor direction inputs: **PB2 / PB3**
- LCD: **I2C**
- PC GUI communication: **USART, 9600 baud**

## Control Behaviour

In automatic mode, the uploaded firmware uses configurable low and high thresholds.

- Below the low threshold: fan command is zero.
- Between thresholds: PWM is mapped into an intermediate range.
- At or above the high threshold: maximum PWM command is applied.
- In manual mode: the GUI can directly set a PWM value from 0 to 255.

The firmware also contains DHT11 timeout handling, LCD status output, serial command parsing, and AVR idle-sleep support.
