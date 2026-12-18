# Firmware changes and verification

## Original project

The [original prototype](https://github.com/Afwadh4701/temperature-controlled-fan-system/tree/545c27380ea8129408561612e95160476d2234a1) used an ATmega328P and a Python desktop app. The current code keeps the control curve and updates the timing, protocol and interface.

The original report describes 23 °C and 27 °C in one section and an idle value of zero at 24 °C in another. The submitted source code defaults to 24 °C and 30 °C, with a command of 100 exactly at 24 °C. The original loop sent the previous command alongside the new temperature before recomputing the output. The available evidence cannot establish which firmware version or thresholds produced every screenshot. The README uses the source defaults and identifies the original serial example separately.

The photos, serial capture, original circuit drawing and demonstration video document the original project. Earlier screenshots use an RPM label for the PWM command. The prototype has no rotation sensor.

## Changes since the prototype

- Separated the sampling clock from fan PWM and calculated the output before publishing each successful sample. Preserved the original control curve.
- Added a bounded receive queue. The UART interrupt now buffers bytes and the main loop validates the commands. Invalid threshold pairs cannot partially update the controller.
- Matched the desktop refresh action to a firmware status reply. A confirmation changes the displayed mode. Sensor errors and stale readings have separate messages.
- Retained the Tkinter dashboard, controls, analytics and settings. Added humidity to the dashboard and export, exposed the threshold controls and moved serial polling onto the Tk event loop. The labels distinguish the motor command from physical rotation speed.
- Added a synthetic demonstration and automated tests. The demonstration runs without a physical board.

## Verification

The 12 offline tests exercised the supplied reading, malformed packets, partial lines, manual control, threshold order, chart units, JSON export, disconnection and the last-100-sample limit. Host-compiled C and the Python demonstration agreed for all 65,025 whole-degree combinations of temperature and valid low/high thresholds between 0 and 50 inclusive.

The desktop tests used Tcl variables, a non-interactive Matplotlib backend and substitute devices. A separate host check used simulated register values to exercise timer initialisation, command reception and motor outputs. These checks do not establish timing, communication or electrical behaviour on the physical device.

## Hardware test plan

1. Build the firmware for an ATmega328P using the supplied Makefile. Review the flash and SRAM size.
2. Open the desktop demo on a computer with a display. Check the control tab, resizing, graph updates and JSON exports.
3. On a verified bench setup, confirm the board starts in automatic mode. Check the approximate two-second sample interval, display and PWM at 23, 24, 25, 29 and 30 °C, using controlled inputs where appropriate.
4. Confirm manual commands of 0, 160 and 255, then return to automatic. Verify that an invalid threshold pair leaves the previous settings intact.
5. Check the sensor fault indication and recovery. Review whether holding the last command on sensor failure is appropriate for the intended use.

The full AVR build, visual desktop session and hardware retest are pending.
