# Serial messages

The revised firmware uses ASCII at 9,600 baud, 8 data bits, no parity and one stop bit. End a command with LF or CRLF. Commands are uppercase. The command buffer holds 31 characters before LF, including any CR.

## Desktop to board

| Command | Effect |
| --- | --- |
| `AUTO` | Resume temperature control using the latest valid reading, or stay off until the first one. |
| `MANUAL` | Hold the current PWM value. |
| `SPEED:160` | Request an integer from 0 to 255 in manual mode. |
| `THRESH:30,24` | Set the high threshold first and the low threshold second. Use whole degrees with 0 ≤ low < high ≤ 50. |
| `STATUS` | Request the current mode, thresholds and PWM without adding a sample. |

Changes are held in RAM. A restart restores automatic mode and the 24 °C and 30 °C defaults.

## Board to desktop

| Example | Meaning |
| --- | --- |
| `25,68,116` | One fresh sample with temperature in °C, relative humidity in percent and PWM command. |
| `STATE:AUTO,30,24,116` | Mode, high threshold, low threshold and current command. Sent at startup and after a valid command. |
| `ERR:COMMAND` | Malformed request, invalid value or speed command in automatic mode. |
| `ERR:RX` | UART error or receive queue overflow. The firmware discards input up to the next newline to regain alignment. |
| `ERR:SENSOR` | The sensor sample failed. Existing output is retained and the app receives no new measurement. |

The dashboard changes its displayed mode on confirmation. The original GitHub firmware did not implement the revised state response. Use the firmware and desktop app from the same revision.

The app records arrival timestamps, temperature, humidity and PWM in parallel arrays. The `source` field identifies `serial` or `synthetic-demo`. Status replies do not add readings to the charts or JSON history.
