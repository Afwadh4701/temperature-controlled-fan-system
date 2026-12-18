import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import argparse
from protocol import Demo, Reading, State, parse_line, threshold_command

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None

import time
import json
from datetime import datetime
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np

# Dashboard palette
COLORS = {
    'primary': '#FF6B6B',
    'secondary': '#4ECDC4',
    'accent': '#166B8C',
    'success': '#007665',
    'warning': '#FFEAA7',
    'danger': '#AD461E',
    'purple': '#52509B',
    'orange': '#FFB347',
    'dark': '#2D3047',
    'light': '#FDFFFC',
    'gradient_start': '#103548',
    'gradient_end': '#764ba2',
    'card_bg': '#FFFFFF',
    'header_bg': '#4A4E69'
}

class FanControlApp:
    def __init__(self, root, demo=False):
        self.root = root
        self.demo = Demo() if demo else None
        self.root.title("Temperature-controlled fan" + (" | SIMULATED DATA" if demo else ""))
        self.root.geometry("1400x900")
        self.root.configure(bg=COLORS['light'])

        # Make window resizable
        self.root.minsize(1000, 650)

        # Serial connection
        self.ser = None
        self.connected = False

        # Data storage
        self.temperature_data = []
        self.speed_data = []
        self.humidity_data = []
        self.rx = bytearray()
        self.rx_discard = False
        self.last_state = None
        self.last_sample = None
        self.note = tk.StringVar(value="Select a port in Settings to begin.")
        self.humidity = tk.StringVar(value="--")
        self.timestamps = []

        # Current values
        self.current_temp = tk.StringVar(value="--")
        self.current_speed = tk.StringVar(value="--")
        self.current_mode = tk.StringVar(value="--")
        self.connection_status = tk.StringVar(value="DISCONNECTED")

        self.setup_styles()
        self.setup_gui()
        if self.demo:
            self.connected = True
            self.connection_status.set("DEMO  /  SIMULATED")
            self.process_data(self.demo.command("STATUS"))
            self.demo_step()
        self.root.after(75, self.poll_serial)

    def setup_styles(self):
        """Configure styles"""
        style = ttk.Style()

        # Modern theme configuration
        style.theme_use('clam')

        # Custom styles for appearance
        style.configure('Gradient.TFrame', background=COLORS['gradient_start'])
        style.configure('Card.TFrame', background=COLORS['card_bg'], relief='raised', borderwidth=2)

        # Ultra modern buttons
        style.configure('Gradient.TButton',
                       background=COLORS['gradient_start'],
                       foreground='white',
                       font=('Arial', 11, 'bold'),
                       padding=(25, 12),
                       focuscolor=COLORS['gradient_end'])

        style.map('Gradient.TButton',
                 background=[('active', COLORS['gradient_end']),
                           ('pressed', COLORS['purple'])])

        style.configure('Success.TButton',
                       background=COLORS['success'],
                       foreground='white',
                       font=('Arial', 11, 'bold'),
                       padding=(25, 12))

        style.configure('Warning.TButton',
                       background=COLORS['warning'],
                       foreground=COLORS['dark'],
                       font=('Arial', 11, 'bold'),
                       padding=(25, 12))

        style.configure('Accent.TButton',
                       background=COLORS['accent'],
                       foreground='white',
                       font=('Arial', 11, 'bold'),
                       padding=(25, 12))

    def setup_gui(self):
        # Main container with gradient
        main_container = ttk.Frame(self.root, style='Gradient.TFrame')
        main_container.pack(fill='both', expand=True)

        # Create header with gradient
        self.create_header(main_container)

        # Content area with white background
        content_frame = ttk.Frame(main_container, style='Card.TFrame')
        content_frame.pack(fill='both', expand=True, padx=20, pady=20)

        # Create notebook with modern style
        notebook = self.notebook = ttk.Notebook(content_frame)
        notebook.pack(fill='both', expand=True)

        # Create tabs
        self.create_dashboard_tab(notebook)
        self.create_control_tab(notebook)
        self.create_analytics_tab(notebook)
        self.create_settings_tab(notebook)

    def create_header(self, parent):
        bar = ttk.Frame(parent, style="Gradient.TFrame")
        bar.pack(fill="x", padx=26, pady=12)
        for title, variable, size, side in [
            ("Temperature-controlled fan", None, 21, "left"),
            ("", self.connection_status, 12, "right"),
            ("", self.current_mode, 12, "right"),
        ]:
            label = tk.Label(bar, bg=COLORS["gradient_start"], fg="white",
                             font=("Arial", size, "bold"), text=title)
            if variable is not None:
                label.configure(textvariable=variable)
            label.pack(side=side, padx=12)
        tk.Label(parent, textvariable=self.note, font=("Arial", 11),
                 bg=COLORS["gradient_start"], fg="white").pack(anchor="w", padx=38)

    def create_dashboard_tab(self, notebook):
        """Create the dashboard"""
        dashboard_frame = ttk.Frame(notebook, style='Card.TFrame')
        notebook.add(dashboard_frame, text="Dashboard")

        # Main grid layout
        main_grid = ttk.Frame(dashboard_frame, style='Card.TFrame')
        main_grid.pack(fill='both', expand=True, padx=20, pady=20)

        # Top row - Big data cards
        top_row = ttk.Frame(main_grid, style='Card.TFrame')
        top_row.pack(fill='x', pady=(0, 20))

        # Temperature card
        temp_card = self.create_card(top_row, "TEMPERATURE", self.current_temp, "°C", COLORS['danger'])
        temp_card.pack(side='left', fill='both', expand=True, padx=(0, 15))

        # Speed card
        speed_card = self.create_card(top_row, "FAN COMMAND", self.current_speed, "PWM / 255", COLORS['accent'])
        speed_card.pack(side='left', fill='both', expand=True, padx=(0, 15))

        humidity = self.create_card(top_row, "HUMIDITY", self.humidity, "% RH", COLORS["purple"])
        humidity.pack(side="left", fill="both", expand=True, padx=(0, 15))

        # Status card
        status_card = self.create_status_card(top_row)
        status_card.pack(side='left', fill='both', expand=True)

        # Bottom row - Graphs
        bottom_row = ttk.Frame(main_grid, style='Card.TFrame')
        bottom_row.pack(fill='both', expand=True)

        self.create_graphs(bottom_row)

    def create_card(self, parent, title, value_var, unit, color):
        """Create data cards"""
        card = tk.Frame(parent, bg=COLORS['card_bg'], relief='raised', bd=3, padx=20, pady=20)

        # Title with icon
        title_label = tk.Label(card, text=title, font=('Arial', 13, 'bold'),
                              bg=COLORS['card_bg'], fg=COLORS['dark'])
        title_label.pack(anchor='w', pady=(0, 15))

        # Big value display
        value_label = tk.Label(card, textvariable=value_var,
                              font=('Arial', 33, 'bold'),
                              bg=COLORS['card_bg'], fg=color)
        value_label.pack(anchor='w')

        # Unit
        unit_label = tk.Label(card, text=unit, font=('Arial', 14),
                             bg=COLORS['card_bg'], fg=COLORS['dark'])
        unit_label.pack(anchor='w')

        # Decorative line
        sep = tk.Frame(card, height=3, bg=color)
        sep.pack(fill='x', pady=10)

        return card

    def create_status_card(self, parent):
        """Create a status card"""
        card = tk.Frame(parent, bg=COLORS['card_bg'], relief='raised', bd=3, padx=20, pady=20)

        tk.Label(card, text="SYSTEM STATUS", font=('Arial', 13, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 15))

        # Mode display
        mode_frame = tk.Frame(card, bg=COLORS['card_bg'])
        mode_frame.pack(fill='x', pady=10)

        tk.Label(mode_frame, text="Mode", font=('Arial', 12, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(side='left')

        mode_display = tk.Label(mode_frame, textvariable=self.current_mode,
                               font=('Arial', 14, 'bold'),
                               bg=COLORS['success'], fg='white',
                               padx=15, pady=5)
        mode_display.pack(side='right')

        # Quick actions
        action_frame = tk.Frame(card, bg=COLORS['card_bg'])
        action_frame.pack(fill='x', pady=20)

        tk.Button(action_frame, text="REFRESH", font=('Arial', 10, 'bold'),
                 bg=COLORS['accent'], fg='white', padx=20, pady=8,
                 command=self.force_refresh).pack(side='left', padx=(0, 10))

        tk.Button(action_frame, text="REPORT", font=('Arial', 10, 'bold'),
                 bg=COLORS['purple'], fg='white', padx=20, pady=8,
                 command=self.generate_report).pack(side='left')

        return card

    def create_graphs(self, parent):
        """Create graphs with proper layout"""
        graph_frame = tk.Frame(parent, bg=COLORS['card_bg'], relief='raised', bd=3, padx=15, pady=15)
        graph_frame.pack(fill='both', expand=True)

        tk.Label(graph_frame, text="LIVE PERFORMANCE ANALYTICS",
                font=('Arial', 13, 'bold'), bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 15))

        self.fig = Figure(figsize=(10, 4.3), layout="constrained")
        self.ax1, self.ax2 = self.fig.subplots(2, 1, sharex=True)
        self.canvas = FigureCanvasTkAgg(self.fig, graph_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self.update_plots()

    def create_control_tab(self, notebook):
        """Create the control panel"""
        control_frame = ttk.Frame(notebook, style='Card.TFrame')
        notebook.add(control_frame, text="Control")

        main_control = tk.Frame(control_frame, bg=COLORS['card_bg'])
        main_control.pack(fill='both', expand=True, padx=30, pady=30)

        # Left side - Mode control
        left_side = tk.Frame(main_control, bg=COLORS['card_bg'])
        left_side.pack(side='left', fill='both', expand=True, padx=(0, 20))

        self.create_mode_control_panel(left_side)

        # Right side - Manual control
        right_side = tk.Frame(main_control, bg=COLORS['card_bg'])
        right_side.pack(side='right', fill='both', expand=True)

        self.create_manual_control_panel(right_side)

    def create_mode_control_panel(self, parent):
        """Create mode control panel"""
        mode_panel = tk.Frame(parent, bg=COLORS['card_bg'], relief='raised', bd=3, padx=25, pady=25)
        mode_panel.pack(fill='both', expand=True)

        tk.Label(mode_panel, text="OPERATION MODES", font=('Arial', 18, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 20))

        # Mode description
        desc_text = """Auto mode follows the temperature thresholds.
Manual mode holds a PWM value from 0 to 255.
The display shows the board's last confirmed setting."""

        desc_label = tk.Label(mode_panel, text=desc_text, font=('Arial', 11),
                            bg=COLORS['card_bg'], fg=COLORS['dark'], justify='left')
        desc_label.pack(anchor='w', pady=(0, 30))

        # Big mode buttons
        button_frame = tk.Frame(mode_panel, bg=COLORS['card_bg'])
        button_frame.pack(fill='x')

        self.auto_btn = tk.Button(button_frame, text="ACTIVATE AUTO MODE",
                                 font=('Arial', 14, 'bold'),
                                 bg=COLORS['success'], fg='white',
                                 padx=30, pady=15,
                                 command=lambda: self.set_mode("AUTO"))
        self.auto_btn.pack(fill='x', pady=10)

        self.manual_btn = tk.Button(button_frame, text="ACTIVATE MANUAL MODE",
                                   font=('Arial', 14, 'bold'),
                                   bg=COLORS['warning'], fg=COLORS['dark'],
                                   padx=30, pady=15,
                                   command=lambda: self.set_mode("MANUAL"))
        self.manual_btn.pack(fill='x', pady=10)

        limits = tk.Frame(mode_panel, bg="white")
        limits.pack(fill="x", pady=12)
        self.low = tk.StringVar(value="24")
        self.high = tk.StringVar(value="30")
        for label, value in [("Low °C", self.low), ("High °C", self.high)]:
            tk.Label(limits, text=label, bg="white").pack(side="left", padx=4)
            tk.Entry(limits, textvariable=value, width=4).pack(side="left", padx=4)
        tk.Button(limits, text="Set thresholds", command=self.apply_thresholds).pack(side="left", padx=10)
        self.update_mode_buttons()

    def create_manual_control_panel(self, parent):
        """Create manual control panel"""
        manual_panel = tk.Frame(parent, bg=COLORS['card_bg'], relief='raised', bd=3, padx=25, pady=25)
        manual_panel.pack(fill='both', expand=True)

        tk.Label(manual_panel, text="MANUAL CONTROL", font=('Arial', 18, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 20))

        # Big speed display
        speed_display_frame = tk.Frame(manual_panel, bg=COLORS['card_bg'])
        speed_display_frame.pack(fill='x', pady=20)

        tk.Label(speed_display_frame, text="CURRENT PWM:", font=('Arial', 13, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w')

        self.speed_display = tk.Label(speed_display_frame, textvariable=self.current_speed,
                                     font=('Arial', 48, 'bold'), bg=COLORS['card_bg'], fg=COLORS['accent'])
        self.speed_display.pack(anchor='w')

        tk.Label(speed_display_frame, text="/255 MAX", font=('Arial', 14),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w')

        # PWM slider
        slider_frame = tk.Frame(manual_panel, bg=COLORS['card_bg'])
        slider_frame.pack(fill='x', pady=30)

        tk.Label(slider_frame, text="ADJUST FAN PWM:", font=('Arial', 14, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w')

        self.speed_scale = tk.Scale(slider_frame, from_=0, to=255, orient='horizontal',
                                   length=400, sliderlength=30, width=25,
                                   bg=COLORS['card_bg'], fg=COLORS['dark'],
                                   troughcolor=COLORS['light'],
                                   highlightbackground=COLORS['card_bg'])
        self.speed_scale.set(128)
        self.speed_scale.pack(fill='x', pady=15)

        # Apply button
        self.apply_btn = tk.Button(manual_panel, text="APPLY PWM",
                                  font=('Arial', 14, 'bold'),
                                  bg=COLORS['purple'], fg='white',
                                  padx=30, pady=12,
                                  command=self.apply_manual_speed)
        self.apply_btn.pack(fill='x', pady=20)

        self.update_manual_controls()

    def create_analytics_tab(self, notebook):
        """Create analytics tab"""
        analytics_frame = ttk.Frame(notebook, style='Card.TFrame')
        notebook.add(analytics_frame, text="Analytics")

        analytics_content = tk.Frame(analytics_frame, bg=COLORS['card_bg'])
        analytics_content.pack(fill='both', expand=True, padx=30, pady=30)

        # Header
        tk.Label(analytics_content, text="PERFORMANCE ANALYTICS",
                font=('Arial', 22, 'bold'), bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 20))

        # Control buttons
        control_frame = tk.Frame(analytics_content, bg=COLORS['card_bg'])
        control_frame.pack(fill='x', pady=(0, 20))

        buttons = [
            ("GENERATE REPORT", COLORS['success'], self.generate_report),
            ("EXPORT DATA", COLORS['accent'], self.save_data),
            ("LIVE ANALYTICS", COLORS['purple'], self.live_analytics),
            ("CLEAR DATA", COLORS['danger'], self.clear_data)
        ]

        for text, color, command in buttons:
            btn = tk.Button(control_frame, text=text, font=('Arial', 11, 'bold'),
                          bg=color, fg='white', padx=20, pady=10,
                          command=command)
            btn.pack(side='left', padx=(0, 10))

        # Report area
        report_frame = tk.Frame(analytics_content, bg=COLORS['card_bg'], relief='raised', bd=3)
        report_frame.pack(fill='both', expand=True)

        self.report_text = scrolledtext.ScrolledText(report_frame,
                                                    font=('Consolas', 10),
                                                    bg='#2C2C2C',
                                                    fg='white',
                                                    insertbackground='white')
        self.report_text.pack(fill='both', expand=True, padx=10, pady=10)

        # Welcome message
        welcome_msg = "Generate a report or export the latest 100 samples as JSON.\n"
        self.report_text.insert('1.0', welcome_msg)

    def create_settings_tab(self, notebook):
        """Create settings tab"""
        settings_frame = ttk.Frame(notebook, style='Card.TFrame')
        notebook.add(settings_frame, text="Settings")

        settings_content = tk.Frame(settings_frame, bg=COLORS['card_bg'])
        settings_content.pack(fill='both', expand=True, padx=30, pady=30)

        tk.Label(settings_content, text="SYSTEM CONFIGURATION",
                font=('Arial', 22, 'bold'), bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 30))

        # Connection settings
        conn_frame = tk.Frame(settings_content, bg=COLORS['card_bg'], relief='raised', bd=3, padx=20, pady=20)
        conn_frame.pack(fill='x', pady=(0, 20))

        tk.Label(conn_frame, text="SERIAL CONNECTION", font=('Arial', 13, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 15))

        conn_controls = tk.Frame(conn_frame, bg=COLORS['card_bg'])
        conn_controls.pack(fill='x')

        tk.Label(conn_controls, text="COM Port:", font=('Arial', 12, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(side='left', padx=(0, 10))

        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(conn_controls, textvariable=self.port_var,
                                      state="readonly", width=15, font=('Arial', 11))
        self.port_combo.pack(side='left', padx=(0, 10))

        connect_btn = tk.Button(conn_controls, text="CONNECT", font=('Arial', 11, 'bold'),
                               bg=COLORS['success'], fg='white', padx=20, pady=8,
                               command=self.connect_serial)
        connect_btn.pack(side='left', padx=(0, 10))

        disconnect_btn = tk.Button(conn_controls, text="DISCONNECT", font=('Arial', 11, 'bold'),
                                  bg=COLORS['danger'], fg='white', padx=20, pady=8,
                                  command=self.disconnect_serial)
        disconnect_btn.pack(side='left')

        tk.Button(conn_controls, text="Scan", command=self.refresh_ports).pack(side="left", padx=10)
        # System info
        info_frame = tk.Frame(settings_content, bg=COLORS['card_bg'], relief='raised', bd=3, padx=20, pady=20)
        info_frame.pack(fill='x')

        tk.Label(info_frame, text="ABOUT THE CONTROLLER", font=('Arial', 13, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 15))

        info_text = """Arduino Uno R3 / ATmega328P
Temperature and humidity from the DHT11
Serial connection at 9600 baud
Automatic thresholds or direct PWM control
The fan command ranges from 0 to 255.
Use the matched firmware for mode and threshold feedback."""

        info_label = tk.Label(info_frame, text=info_text, font=('Arial', 10),
                             bg=COLORS['card_bg'], fg=COLORS['dark'], justify='left')
        info_label.pack(anchor='w')

        self.refresh_ports()

    def update_mode_buttons(self):
        """Update mode buttons with styling"""
        if self.current_mode.get() == "AUTO":
            self.auto_btn.configure(bg=COLORS['success'], fg='white', state='normal')
            self.manual_btn.configure(bg='#E0E0E0', fg=COLORS['dark'], state='normal')
        else:
            self.auto_btn.configure(bg='#E0E0E0', fg=COLORS['dark'], state='normal')
            active = self.current_mode.get() == "MANUAL"
            self.manual_btn.configure(bg=COLORS["warning"] if active else "#E0E0E0", fg=COLORS["dark"])

    def update_manual_controls(self):
        """Update manual controls with styling"""
        if self.current_mode.get() == "MANUAL":
            self.speed_scale.configure(state='normal', troughcolor=COLORS['accent'])
            self.apply_btn.configure(state='normal', bg=COLORS['purple'])
            self.speed_display.configure(fg=COLORS['accent'])
        else:
            self.speed_scale.configure(state='disabled', troughcolor='#CCCCCC')
            self.apply_btn.configure(state='disabled', bg='#CCCCCC')
            self.speed_display.configure(fg='#666666')

    def force_refresh(self):
        self.send_command("STATUS")

    def live_analytics(self):
        self.force_refresh()
        self.update_plots()

    def generate_report(self):
        """Generate analytics report"""
        try:
            if not self.temperature_data:
                self.report_text.delete('1.0', tk.END)
                self.report_text.insert('1.0', "No data available for report generation.")
                messagebox.showwarning("No Data", "No data available for report generation.")
                return

            report = (
                f"Fan controller    {datetime.now():%Y-%m-%d %H:%M:%S}\n"
                f"Source           {'Synthetic demo' if self.demo else 'Serial port'}\n"
                f"Samples          {len(self.temperature_data)}\n"
                f"Temperature      {min(self.temperature_data):.1f} to {max(self.temperature_data):.1f} °C\n"
                f"Mean temperature {np.mean(self.temperature_data):.1f} °C\n"
                f"Std deviation    {np.std(self.temperature_data):.2f} °C\n"
                f"Mean humidity    {np.mean(self.humidity_data):.1f}% RH\n"
                f"PWM range        {min(self.speed_data)} to {max(self.speed_data)} of 255\n"
                f"Mean PWM         {np.mean(self.speed_data):.1f} of 255\n"
                f"Last mode        {self.current_mode.get()}\n"
            )
            self.report_text.delete('1.0', tk.END)
            self.report_text.insert('1.0', report)
            self.notebook.select(2)
            messagebox.showinfo("Report Generated", "Analytics report has been generated successfully!")

        except Exception as e:
            messagebox.showerror("Report Error", f"Failed to generate report: {e}")

    def refresh_ports(self):
        if self.demo or not serial:
            self.port_var.set("Demo" if self.demo else "Install pyserial")
            return
        ports = [port.device for port in serial.tools.list_ports.comports()]
        self.port_combo["values"] = ports
        if self.port_var.get() not in ports:
            self.port_var.set(ports[0] if ports else "No ports found")

    def connect_serial(self):
        if self.demo:
            self.note.set("Demo uses synthetic samples. Restart without --demo to use hardware.")
            return
        if self.connected:
            return
        port = self.port_var.get()
        if not serial or port not in self.port_combo["values"]:
            self.note.set("Check pyserial, scan for ports and choose a connected board.")
            return
        try:
            self.ser = serial.Serial(port, 9600, timeout=0, write_timeout=0.25)
        except (OSError, ValueError) as exc:
            self.note.set(f"Connection failed. {exc}")
            return
        self.connected = True
        self.connection_status.set("CONNECTED  /  " + port)
        self.note.set("Waiting for the board to initialise.")
        self.rx.clear()
        self.rx_discard = False
        self.temperature_data.clear()
        self.humidity_data.clear()
        self.speed_data.clear()
        self.timestamps.clear()
        self.report_text.delete("1.0", tk.END)
        self.update_plots()
        link = self.ser
        self.root.after(2100, lambda: self.send_command("STATUS") if link is self.ser else None)

    def disconnect_serial(self):
        if self.demo:
            self.note.set("Demo runs locally. Close the window to stop it.")
            return
        if self.ser:
            try:
                self.ser.close()
            except OSError:
                pass
        self.ser = None
        self.connected = False
        self.last_sample = self.last_state = None
        self.connection_status.set("DISCONNECTED")
        self.note.set("Disconnected. Existing plots show the previous session.")
        for var in (self.current_temp, self.humidity, self.current_speed, self.current_mode):
            var.set("--")
        self.update_manual_controls()
        self.update_mode_buttons()

    def demo_step(self):
        self.process_data(self.demo.sample())
        self.root.after(2000, self.demo_step)

    def poll_serial(self):
        """Drain a bounded amount per tick. All Tk work stays on the event thread."""
        try:
            if self.ser and self.connected:
                n = min(512, self.ser.in_waiting)
                if n:
                    self.feed_bytes(self.ser.read(n))
                if self.last_sample and time.monotonic() - self.last_sample > 6:
                    self.note.set("No new sensor data for 6 seconds. The readings may be stale.")
        except (OSError, ValueError) as exc:
            self.disconnect_serial()
            self.note.set(f"Lost serial connection. {exc}")
        finally:
            self.root.after(75, self.poll_serial)

    def feed_bytes(self, chunk):
        for value in chunk:
            if value == 10:
                if not self.rx_discard:
                    self.process_data(self.rx.decode("ascii", errors="replace").rstrip("\r"))
                self.rx.clear()
                self.rx_discard = False
            elif len(self.rx) >= 64:
                self.rx_discard = True
            elif not self.rx_discard:
                self.rx.append(value)

    def process_data(self, line):
        packet = parse_line(line)
        if isinstance(packet, State):
            self.current_mode.set(packet.mode)
            self.current_speed.set(str(packet.pwm))
            self.low.set(str(packet.low))
            self.high.set(str(packet.high))
            self.last_state = packet
            self.update_mode_buttons()
            self.update_manual_controls()
            self.note.set(f"Confirmed {packet.mode}   /   Low {packet.low} °C   /   High {packet.high} °C")
        elif isinstance(packet, Reading):
            self.last_sample = time.monotonic()
            self.current_temp.set(str(packet.temperature))
            self.humidity.set(str(packet.humidity))
            self.current_speed.set(str(packet.pwm))
            for series, value in [
                (self.temperature_data, packet.temperature),
                (self.speed_data, packet.pwm),
                (self.humidity_data, packet.humidity),
                (self.timestamps, time.time()),
            ]:
                series.append(value)
                del series[:-100]
            suffix = "Synthetic demo" if self.demo else "Serial data"
            self.note.set(f"{suffix}   /   Last sample {datetime.now():%H:%M:%S}")
            self.update_plots()
        elif line == "ERR:SENSOR":
            self.note.set("Sensor read failed. Displaying the last valid sample.")
        elif line.startswith("ERR:"):
            self.note.set("Board rejected the command. Check the mode, limits and connection.")

    def send_command(self, command):
        if self.demo:
            self.process_data(self.demo.command(command))
        elif self.connected and self.ser:
            try:
                self.ser.write((command + "\n").encode("ascii"))
                self.note.set("Waiting for confirmation from the board.")
            except (OSError, ValueError) as exc:
                self.disconnect_serial()
                self.note.set(f"Write failed. {exc}")
        else:
            self.note.set("Connect a board under Settings to send commands.")

    def set_mode(self, mode):
        if mode in ("AUTO", "MANUAL"):
            self.send_command(mode)

    def apply_thresholds(self):
        try:
            self.send_command(threshold_command(self.low.get(), self.high.get()))
        except ValueError as exc:
            self.note.set(str(exc))

    def apply_manual_speed(self):
        if self.current_mode.get() == "MANUAL":
            self.send_command(f"SPEED:{self.speed_scale.get()}")

    def save_data(self):
        """Save collected data to file"""
        try:
            filename = f"fan_control_data_{datetime.now():%Y%m%d_%H%M%S_%f}.json"
            data = {
                'timestamp': datetime.now().isoformat(),
                'temperature_data': self.temperature_data,
                'source': 'synthetic-demo' if self.demo else 'serial',
                'humidity_percent': self.humidity_data,
                'pwm_command': self.speed_data,
                'timestamps': self.timestamps,
                'current_mode': self.current_mode.get(),
                'summary': {
                    'avg_temperature': np.mean(self.temperature_data) if self.temperature_data else 0,
                    'avg_pwm': np.mean(self.speed_data) if self.speed_data else 0,
                    'data_points': len(self.temperature_data)
                }
            }

            with open(filename, "x", encoding="utf-8") as f:
                json.dump(data, f, indent=2)

            messagebox.showinfo("Success", f"Data saved to {filename}")

        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save data: {e}")

    def clear_data(self):
        """Clear collected data"""
        if messagebox.askyesno("Confirm", "Clear all collected data?"):
            self.temperature_data.clear()
            self.speed_data.clear()
            self.humidity_data.clear()
            self.timestamps.clear()
            self.update_plots()
            self.report_text.delete('1.0', tk.END)
            self.report_text.insert('1.0', "Data cleared successfully.\n")

    def update_plots(self):
        draw_history(self.ax1, self.ax2, self.timestamps, self.temperature_data, self.speed_data)
        self.canvas.draw_idle()


def draw_history(ax1, ax2, timestamps, temperatures, commands):
    """Render the same timelines for the Tk dashboard and the offline preview."""
    elapsed = [t - timestamps[0] for t in timestamps]
    for ax, values, ylabel, colour in (
        (ax1, temperatures, "Temperature (°C)", "#B54C17"),
        (ax2, commands, "PWM (0–255)", "#00786D"),
    ):
        ax.clear()
        ax.set_facecolor("#F4F8F9")
        ax.spines[:].set_visible(False)
        ax.set_ylabel(ylabel, color="#173345")
        ax.grid(axis="y", color="#DAE6E8", linewidth=0.7)
        ax.tick_params(colors="#405D6F", length=0, pad=5)
        if elapsed:
            ax.plot(elapsed, values, color=colour, linewidth=2, marker="o", markersize=4,
                    drawstyle="steps-post" if ax is ax2 else "default")
        else:
            ax.text(.5, .5, "Waiting for readings", ha="center", va="center",
                    transform=ax.transAxes, color="#405D6F")
    ax2.set_ylim(-10, 265)
    ax2.set_yticks([0, 100, 200, 255])
    ax2.set_xlabel("Elapsed time (s)", color="#173345")


def main():
    parser = argparse.ArgumentParser(description="Desktop monitor for the ATmega328P fan controller")
    parser.add_argument("--demo", action="store_true", help="Use synthetic readings without a serial port")
    args = parser.parse_args()
    root = tk.Tk()
    app = FanControlApp(root, args.demo)
    root.geometry(f"{min(1400, root.winfo_screenwidth())}x{min(900, root.winfo_screenheight()-65)}")

    def on_closing():
        if app.ser and app.ser.is_open:
            app.ser.close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()
