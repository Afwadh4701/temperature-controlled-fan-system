# Temperature-Controlled Fan System with Python GUI

An embedded-systems project that combines **ATmega328P/Arduino Uno firmware**, a **DHT11 temperature and humidity sensor**, **PWM motor control**, an **I2C LCD**, and a **Python Tkinter desktop GUI** for real-time monitoring and manual/automatic fan control.

> Developed as the B31DD Embedded Systems mini project at Heriot-Watt University.

[![Demo Video](https://img.shields.io/badge/YouTube-Demo-red?logo=youtube)](https://youtu.be/PRpInFFTKfk)

## Project Overview

The system reads ambient temperature and humidity with a DHT11 sensor and controls a DC fan through an L293D motor driver. In automatic mode, the fan command changes according to configurable temperature thresholds. In manual mode, the desktop application can directly set the PWM command over UART.

The project was implemented using **register-level AVR C** for the ATmega328P and a **Python/Tkinter GUI** for live monitoring, control, analytics, and data export.

![System hardware](assets/hardware-running.jpg)

## Key Features

- DHT11 temperature and humidity acquisition
- Register-level AVR C firmware for the ATmega328P
- PWM-based DC fan control
- Automatic and manual operating modes
- 16×2 I2C LCD for local feedback
- UART serial communication at 9600 baud
- Python Tkinter desktop dashboard
- Live temperature and fan-command plots
- JSON data export and basic performance statistics
- Sensor timeout/error handling
- Idle sleep support in the embedded firmware

## System Architecture

```mermaid
flowchart LR
    DHT[DHT11 Sensor] --> MCU[ATmega328P / Arduino Uno]
    MCU --> LCD[16x2 I2C LCD]
    MCU --> DRIVER[L293D Motor Driver]
    DRIVER --> FAN[DC Fan]
    MCU <-->|UART 9600 baud| GUI[Python Tkinter GUI]
    GUI --> PLOTS[Live Plots / Analytics]
```

## Circuit

![Circuit schematic](assets/circuit-schematic.png)

## Control Logic

The uploaded firmware defaults to:

```c
lowThreshold  = 24;
highThreshold = 30;
```

In **AUTO** mode:

- Temperature below the low threshold → fan off
- Temperature between low and high thresholds → intermediate PWM command
- Temperature at or above the high threshold → maximum PWM command (`255`)

In **MANUAL** mode, a PWM value from `0` to `255` can be sent from the desktop application.

The firmware also supports serial threshold updates through the `THRESH:<high>,<low>` command.

## Desktop GUI

The Python application provides separate dashboard, control, analytics, and settings views.

### Live dashboard

![Live dashboard](assets/gui-dashboard.png)

### Auto / manual control

![Control centre](assets/gui-controls.png)

### Analytics

![Analytics view](assets/gui-analytics.png)

The GUI receives telemetry from the microcontroller, stores recent data points, updates Matplotlib graphs, generates an on-screen statistical report, and can export collected data to JSON.

## Repository Structure

```text
temperature-controlled-fan-system/
├── firmware/
│   └── main.c
├── gui/
│   └── pythonapp.py
├── assets/
│   ├── circuit-schematic.png
│   ├── hardware-idle.jpg
│   ├── hardware-running.jpg
│   ├── gui-dashboard.png
│   ├── gui-controls.png
│   ├── gui-analytics.png
│   └── gui-dashboard-manual.png
├── docs/
│   ├── hardware-overview.md
│   └── serial-protocol.md
├── requirements.txt
├── .gitignore
└── README.md
```

## Hardware

- Arduino Uno R3 / ATmega328P
- DHT11 temperature and humidity sensor
- 16×2 LCD with I2C interface
- L293D motor driver
- DC motor / fan
- Separate motor power supply
- Breadboard and jumper wires

## Firmware

The firmware is located at:

```text
firmware/main.c
```

It implements:

- DHT11 single-wire timing and checksum validation
- I2C communication for the LCD
- UART transmit/receive
- interrupt-driven command reception
- PWM fan control
- automatic/manual mode switching
- configurable thresholds
- sensor error handling
- idle sleep mode

The original project was developed for an **ATmega328P at 16 MHz**.

## Python GUI

Install the Python dependencies:

```bash
pip install -r requirements.txt
```

Then run:

```bash
python gui/pythonapp.py
```

The application scans available serial ports and communicates with the board at **9600 baud**.

> `tkinter` is part of many standard Python installations. On some Linux distributions it may need to be installed separately through the operating system package manager.

## Serial Interface

See [`docs/serial-protocol.md`](docs/serial-protocol.md) for the telemetry format and supported commands.

Typical telemetry:

```text
25,68,116
```

which represents temperature, humidity and the current PWM command.

## Prototype Results

The physical prototype demonstrated:

- successful DHT11 temperature sensing,
- fan response to changing temperature,
- local LCD feedback,
- serial telemetry to the desktop application,
- live GUI visualisation,
- and manual/automatic fan operation.

![Prototype](assets/hardware-idle.jpg)

## Skills Demonstrated

- Embedded C / AVR programming
- ATmega328P peripherals
- PWM and motor control
- UART serial communication
- I2C interfacing
- sensor integration
- interrupt handling
- embedded power-management concepts
- Python GUI development
- real-time data visualisation
- hardware/software integration
- system testing and documentation

## Academic Project Note

This repository presents the source code and selected project visuals in a portfolio-friendly structure. Generated IDE/build artifacts are intentionally excluded.

The original submitted report is **not included in this public-ready package** because its cover page contains a student identifier.

## Demo

🎥 **Project video:** https://youtu.be/PRpInFFTKfk
