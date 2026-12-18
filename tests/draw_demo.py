"""Create a plot of the board-free demo, using the desktop application's plotting code."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gui"))
from protocol import Demo, parse_line
from pythonapp import Figure, draw_history


def main():
    demo = Demo()
    rows = [parse_line(demo.sample()) for _ in range(29)]
    fig = Figure(figsize=(10, 4.3), layout="constrained")
    ax1, ax2 = fig.subplots(2, 1, sharex=True)
    draw_history(ax1, ax2, [i * 2 for i in range(len(rows))],
                 [row.temperature for row in rows], [row.pwm for row in rows])
    fig.suptitle("Automatic mode   /   Simulated readings", fontsize=14,
                 fontweight="bold", color="#103548")
    fig.savefig(ROOT / "assets/demo.png", dpi=140)


if __name__ == "__main__":
    main()
