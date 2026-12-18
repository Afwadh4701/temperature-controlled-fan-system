"""Wire-format helpers and a clearly separated, board-free demonstration."""
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Reading:
    temperature: int
    humidity: int
    pwm: int


@dataclass(frozen=True)
class State:
    mode: str
    high: int
    low: int
    pwm: int


def parse_line(line):
    """Accept only complete readings or state messages inside the board's ranges."""
    if len(line) > 64:
        return None
    text = line.rstrip("\r\n")
    reading = re.fullmatch(r"([0-9]{1,2}),([0-9]{1,3}),([0-9]{1,3})", text)
    if reading:
        t, rh, pwm = map(int, reading.groups())
        if t <= 50 and rh <= 100 and pwm <= 255:
            return Reading(t, rh, pwm)
    state = re.fullmatch(r"STATE:(AUTO|MANUAL),([0-9]{1,2}),([0-9]{1,2}),([0-9]{1,3})", text)
    if state:
        mode, high, low, pwm = state.groups()
        if 0 <= int(low) < int(high) <= 50 and int(pwm) <= 255:
            return State(mode, int(high), int(low), int(pwm))
    return None


def threshold_command(low, high):
    if not all(re.fullmatch(r"[0-9]{1,2}", s) for s in (low, high)):
        raise ValueError("Enter two whole temperatures in degrees Celsius.")
    if not 0 <= int(low) < int(high) <= 50:
        raise ValueError("Use 0 to 50 °C with the lower threshold first.")
    return f"THRESH:{int(high)},{int(low)}"


class Demo:
    """Synthetic readings and local commands. No serial port is opened."""

    def __init__(self):
        self.mode = "AUTO"
        self.high, self.low = 30, 24
        self.temperature = 25
        self.pwm = 0
        self.index = 0
        self._update()

    def _update(self):
        if self.mode == "AUTO":
            t = self.temperature
            if t < self.low:
                self.pwm = 0
            elif t >= self.high:
                self.pwm = 255
            else:
                self.pwm = 100 + 100 * (t - self.low) // (self.high - self.low)

    def sample(self):
        self.temperature = 21 + abs((self.index + 7) % 22 - 11)
        rh = 68 + (self.index % 5) - 2
        self.index += 1
        self._update()
        return f"{self.temperature},{rh},{self.pwm}"

    def command(self, cmd):
        if cmd in ("AUTO", "MANUAL"):
            self.mode = cmd
        elif self.mode == "MANUAL" and re.fullmatch(r"SPEED:[0-9]{1,3}", cmd):
            pwm = int(cmd[6:])
            if pwm > 255:
                return "ERR:COMMAND"
            self.pwm = pwm
        elif re.fullmatch(r"THRESH:[0-9]{1,2},[0-9]{1,2}", cmd):
            high, low = cmd[7:].split(",")
            try:
                threshold_command(low, high)
            except ValueError:
                return "ERR:COMMAND"
            self.high, self.low = int(high), int(low)
        elif cmd != "STATUS":
            return "ERR:COMMAND"
        self._update()
        return f"STATE:{self.mode},{self.high},{self.low},{self.pwm}"
