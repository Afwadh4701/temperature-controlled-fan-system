"""Run offline with python -m unittest discover -s tests -v."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

os.environ["MPLBACKEND"] = "Agg"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gui"))
from protocol import Demo, Reading, State, parse_line, threshold_command
import pythonapp as ui


class ProtocolTests(unittest.TestCase):
    def test_report_capture(self):
        self.assertEqual(parse_line("25,68,116\r\n"), Reading(25, 68, 116))

    def test_status_is_distinct_from_sample(self):
        self.assertEqual(parse_line("STATE:AUTO,30,24,116"), State("AUTO", 30, 24, 116))

    def test_invalid_packets(self):
        for item in ["", "25,68,256", "-1,2,3", "25,101,1", "25,2", "51,20,0", "25,68,10,3",
                     "NaN,3,0", "ERR:SENSOR", "STATE:MANUAL,25,30,42", "THRESH:30,24"]:
            self.assertIsNone(parse_line(item), item)

    def test_threshold_order(self):
        self.assertEqual(threshold_command("21", "32"), "THRESH:32,21")
        for low, high in [("10", "10"), ("23", "22"), ("-1", "40"), ("10", "51"), ("a", "b")]:
            with self.assertRaises(ValueError):
                threshold_command(low, high)

    def test_manual_override(self):
        demo = Demo()
        self.assertEqual(demo.command("SPEED:50"), "ERR:COMMAND")
        demo.command("MANUAL")
        self.assertEqual(demo.command("SPEED:50"), "STATE:MANUAL,30,24,50")
        for _ in range(24):
            self.assertEqual(parse_line(demo.sample()).pwm, 50)
        self.assertEqual(demo.command("SPEED:300"), "ERR:COMMAND")
        self.assertEqual(demo.command("THRESH:30,30"), "ERR:COMMAND")
        self.assertEqual(demo.command("THRESH:24,22"), "STATE:MANUAL,24,22,50")
        self.assertEqual(demo.temperature, 24)
        self.assertEqual(demo.command("AUTO"), "STATE:AUTO,24,22,255")
        self.assertEqual(parse_line(demo.sample()).pwm, 150)  # 23 °C

    @unittest.skipUnless(shutil.which("cc"), "Install a C compiler to include firmware tests")
    def test_c_logic_matches_demo_over_entire_domain(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "test"
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror",
                            str(ROOT / "tests/control_test.c"), "-o", str(exe)], check=True)
            results = subprocess.check_output([str(exe)])
        demo = Demo()
        i = 0
        for low in range(50):
            for high in range(low + 1, 51):
                demo.command(f"THRESH:{high},{low}")
                for t in range(51):
                    demo.temperature = t
                    demo._update()
                    self.assertEqual(demo.pwm, results[i], (t, low, high))
                    i += 1
        self.assertEqual(i, 65025)
        self.assertEqual(len(results), i)


class DesktopTests(unittest.TestCase):
    """Use real Tcl variables without creating a display or opening a port."""
    def setUp(self):
        self.tcl = ui.tk.Tcl()
        root = MagicMock()
        string_var = ui.tk.StringVar

        def controls(app):
            for name in ["auto_btn", "manual_btn", "speed_display", "speed_scale", "apply_btn",
                         "report_text", "notebook", "canvas"]:
                setattr(app, name, MagicMock())
            app.low, app.high = string_var(self.tcl), string_var(self.tcl)

        with patch.object(ui.tk, "StringVar", side_effect=lambda **kw: string_var(self.tcl, **kw)), \
             patch.object(ui.FanControlApp, "setup_styles"), \
             patch.object(ui.FanControlApp, "setup_gui", controls):
            self.app = ui.FanControlApp(root)
        self.app.update_plots = MagicMock()

    def test_split_packet_and_status(self):
        a = self.app
        a.feed_bytes(b"STATE:MANUAL,30,24,20\r\n25,6")
        self.assertEqual(a.current_mode.get(), "MANUAL")
        self.assertEqual(a.temperature_data, [])
        a.feed_bytes(b"8,116\n")
        self.assertEqual(a.temperature_data, [25])
        self.assertEqual(a.humidity.get(), "68")
        self.assertEqual(a.current_speed.get(), "116")

    def test_reject_oversize_and_stale_data(self):
        a = self.app
        a.feed_bytes(b"x" * 100 + b"25,68,116\nERR:SENSOR\n")
        self.assertEqual(a.temperature_data, [])
        self.assertIn("failed", a.note.get())
        a.feed_bytes(b"24,60,100\n")
        self.assertEqual(a.speed_data, [100])

    def test_acknowledgement_and_wire_order(self):
        a = self.app
        a.ser = MagicMock()
        a.connected = True
        a.set_mode("MANUAL")
        a.ser.write.assert_called_once_with(b"MANUAL\n")
        self.assertEqual(a.current_mode.get(), "--")
        a.process_data("STATE:MANUAL,30,24,0")
        a.speed_scale.get.return_value = 160
        a.apply_manual_speed()
        a.ser.write.assert_called_with(b"SPEED:160\n")
        self.assertEqual(a.current_speed.get(), "0")
        a.process_data("STATE:MANUAL,30,24,160")
        self.assertEqual(a.current_speed.get(), "160")
        a.apply_thresholds()
        a.ser.write.assert_called_with(b"THRESH:30,24\n")

    def test_json_export_and_window(self):
        a = self.app
        a.demo = Demo()
        for _ in range(110):
            a.demo_step()
        self.assertEqual(len(a.timestamps), 100)
        with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp), patch.object(ui, "messagebox") as msg:
            a.save_data()
            msg.showerror.assert_not_called()
            data = json.loads(next(Path(tmp).glob("*.json")).read_text())
            self.assertEqual(data["source"], "synthetic-demo")
            self.assertEqual(data["summary"]["data_points"], 100)
            self.assertEqual(len(data["humidity_percent"]), len(data["pwm_command"]))
            a.generate_report()
            self.assertIn("Synthetic demo", a.report_text.insert.call_args.args[1])
            a.clear_data()
            self.assertFalse(any([a.humidity_data, a.speed_data, a.timestamps, a.temperature_data]))

    def test_plot_units(self):
        a = self.app
        a.fig = ui.Figure()
        a.ax1, a.ax2 = a.fig.subplots(2, 1)
        a.process_data("25,68,116")
        with contextlib.redirect_stdout(io.StringIO()) as log:
            ui.FanControlApp.update_plots(a)
        self.assertEqual(log.getvalue(), "")
        self.assertIn("PWM", a.ax2.get_ylabel())
        self.assertEqual(a.ax2.lines[0].get_ydata()[0], 116)

    def test_disconnect_prevents_false_mode_changes(self):
        a = self.app
        a.disconnect_serial()
        a.set_mode("MANUAL")
        self.assertEqual(a.current_mode.get(), "--")
        self.assertIn("Connect", a.note.get())


if __name__ == "__main__":
    unittest.main()
