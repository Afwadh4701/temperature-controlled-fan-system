# Temperature-controlled fan

**[Try the temperature rule](https://afwadh4701.github.io/#project/fan-controller)**

**Afwadh Vezhapilly Basheer · Embedded Systems · Heriot-Watt University Dubai**

I built a fan controller that responds to room temperature and can also take commands from a computer. An ATmega328P reads a DHT11, updates an LCD and controls the motor through an L293D. A Python dashboard plots the readings, sends commands and exports a session as JSON.

[Watch the original prototype](https://youtu.be/PRpInFFTKfk) · [Hardware and pins](docs/hardware-overview.md) · [Serial messages](docs/serial-protocol.md) · [Revision and testing](docs/review.md)

| Fan stopped | Fan running |
| --- | --- |
| ![Prototype with stationary fan](assets/hardware-idle.jpg) | ![Prototype with rotating fan](assets/hardware-running.jpg) |

## What the controller does

The board sends three values over UART at 9,600 baud. In the captured example below, the sensor reads **25 °C** and **68% relative humidity**. The controller sends a **PWM command of 116** on a 0–255 scale. The prototype has no motor rotation sensor.

![Original serial capture showing 25,68,116](assets/serial-capture.png)

In automatic mode the firmware uses two temperature thresholds. With the defaults, the command starts at 100 when the temperature reaches 24 °C. It rises in whole-number steps and jumps to 255 at 30 °C. Manual mode holds the chosen command until it changes or automatic control resumes.

| Temperature (°C) | Below 24 | 24 | 25 | 26 | 27 | 28 | 29 | 30 or above |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PWM command | 0 | 100 | 116 | 133 | 150 | 166 | 183 | 255 |

## Check a reading

At the default thresholds, the [automatic control function](firmware/control.h) computes `100 + 100 × (25 − 24) / (30 − 24)` with integer division. The fractional part drops out, so the command is 116. Compare the result with the third field of the serial capture above.

I use the [serial protocol](docs/serial-protocol.md) to check how a manual override changes the output. For the current board connections, use the [firmware pin map](docs/hardware-overview.md). The photos and diagram show the earlier prototype.

## Try the dashboard without a board

Use Python 3.11 or newer with Tk installed. From the repository root, run the following commands.

```bash
python -m pip install -r requirements.txt
python gui/pythonapp.py --demo
```

Demo mode generates a warming and cooling cycle. Open **Control**, switch to **Manual**, set a PWM value and apply it. The command should stay flat while the temperature changes. Switch back to **Auto** to follow the curve again. The app labels demo exports as synthetic.

![Synthetic temperature cycle and the resulting PWM commands](assets/demo.png)

The dashboard retains the latest 100 samples. **Analytics** generates summary statistics and saves JSON files in the working directory.

## Run the offline checks

```bash
python -m unittest discover -s tests -v
python tests/draw_demo.py
```

A host C compiler named `cc` enables the firmware control test. It checks the C logic against the Python demo over every supported whole-degree input and threshold pair. The second command regenerates the chart with the dashboard’s plotting code.

## Hardware version

Use [firmware/main.c](firmware/main.c) with [firmware/control.h](firmware/control.h) and the matching [desktop app](gui/pythonapp.py). With GNU Make, avr-gcc, avr-libc and AVR binutils installed, build the standalone firmware with `make -C firmware`. For a configured board, start `python gui/pythonapp.py` and use **Settings** to select its port.

The photos, serial example and linked video document the original prototype. The [original schematic](assets/circuit-schematic.png) and older interface screenshots in the assets folder are historical references. Use the [pin map](docs/hardware-overview.md) for the current firmware. The current version separates the PWM and sampling timers, validates serial commands and adds a board-free demo. The 12 offline tests passed. The revised firmware still needs an AVR build and bench test. [Test scope](docs/review.md)
