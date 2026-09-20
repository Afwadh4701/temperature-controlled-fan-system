# Serial Protocol

The firmware and desktop GUI communicate over UART at **9600 baud**.

## Telemetry

The firmware periodically transmits a comma-separated line:

```text
temperature,humidity,pwm_value
```

Example:

```text
25,68,116
```

The Python GUI parses the three values and uses them for the live dashboard and plots.

## Commands

Commands are newline-terminated ASCII strings.

| Command | Purpose |
| --- | --- |
| `AUTO` | Enable temperature-based automatic control |
| `MANUAL` | Enable manual fan-speed control |
| `SPEED:<0-255>` | Set the PWM command while in manual mode |
| `THRESH:<high>,<low>` | Update high and low temperature thresholds in firmware |

### Examples

```text
AUTO
MANUAL
SPEED:160
THRESH:30,24
```

## Notes

The uploaded firmware supports `THRESH:<high>,<low>`. The uploaded GUI directly exposes AUTO/MANUAL mode selection and manual speed control; threshold configuration is not currently exposed as a GUI control.

The GUI also sends a `STATUS` request from some refresh actions. The uploaded firmware does not contain a dedicated `STATUS` command handler, so periodic telemetry remains the primary data-update mechanism.
