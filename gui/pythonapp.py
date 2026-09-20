import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import serial
import serial.tools.list_ports
import threading
import time
import json
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np

# Ultra vibrant color scheme
COLORS = {
    'primary': '#FF6B6B',
    'secondary': '#4ECDC4',
    'accent': '#45B7D1',
    'success': '#96CEB4',
    'warning': '#FFEAA7',
    'danger': '#FF9AA2',
    'purple': '#A593E0',
    'orange': '#FFB347',
    'dark': '#2D3047',
    'light': '#FDFFFC',
    'gradient_start': '#667eea',
    'gradient_end': '#764ba2',
    'card_bg': '#FFFFFF',
    'header_bg': '#4A4E69'
}

class UltraFanControlApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🔥 SMART FAN CONTROL - AI POWERED")
        self.root.geometry("1400x900")
        self.root.configure(bg=COLORS['light'])
        
        # Make window resizable
        self.root.minsize(1200, 800)
        
        # Serial connection
        self.ser = None
        self.connected = False
        
        # Data storage
        self.temperature_data = []
        self.speed_data = []
        self.timestamps = []
        
        # Current values
        self.current_temp = tk.StringVar(value="--")
        self.current_speed = tk.StringVar(value="--")
        self.current_mode = tk.StringVar(value="🤖 AUTO")
        self.connection_status = tk.StringVar(value="🔴 DISCONNECTED")
        
        self.setup_styles()
        self.setup_gui()
        self.auto_connect()
    
    def setup_styles(self):
        """Configure ultra-modern styles"""
        style = ttk.Style()
        
        # Modern theme configuration
        style.theme_use('clam')
        
        # Custom styles for vibrant appearance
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

    def create_gradient_background(self, parent, width, height):
        """Create a beautiful gradient background"""
        canvas = tk.Canvas(parent, width=width, height=height, highlightthickness=0)
        canvas.pack(fill='both', expand=True)
        
        # Create gradient
        for i in range(height):
            r = int(102 + (118 - 102) * i / height)  # Red
            g = int(126 + (85 - 126) * i / height)   # Green  
            b = int(234 + (170 - 234) * i / height)  # Blue
            color = f'#{r:02x}{g:02x}{b:02x}'
            canvas.create_line(0, i, width, i, fill=color)
        
        return canvas

    def setup_gui(self):
        # Main container with gradient
        main_container = ttk.Frame(self.root, style='Gradient.TFrame')
        main_container.pack(fill='both', expand=True)
        
        # Create header with gradient
        self.create_awesome_header(main_container)
        
        # Content area with white background
        content_frame = ttk.Frame(main_container, style='Card.TFrame')
        content_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Create notebook with modern style
        notebook = ttk.Notebook(content_frame)
        notebook.pack(fill='both', expand=True)
        
        # Create stunning tabs
        self.create_dashboard_tab(notebook)
        self.create_control_tab(notebook)
        self.create_analytics_tab(notebook)
        self.create_settings_tab(notebook)

    def create_awesome_header(self, parent):
        """Create an ultra-modern header"""
        header_frame = ttk.Frame(parent, style='Gradient.TFrame', height=120)
        header_frame.pack(fill='x', pady=(0, 0))
        header_frame.pack_propagate(False)
        
        # Main title with emoji
        title_frame = ttk.Frame(header_frame, style='Gradient.TFrame')
        title_frame.pack(fill='both', expand=True, padx=40, pady=20)
        
        title_label = tk.Label(title_frame, 
                              text="🌪️ SMART FAN CONTROL PRO", 
                              font=('Arial', 28, 'bold'),
                              bg=COLORS['gradient_start'],
                              fg='white',
                              pady=10)
        title_label.pack(side='left')
        
        # Status indicators with modern design
        status_frame = ttk.Frame(header_frame, style='Gradient.TFrame')
        status_frame.pack(side='right', padx=40, pady=20)
        
        # Connection status with animated style
        conn_label = tk.Label(status_frame,
                             textvariable=self.connection_status,
                             font=('Arial', 12, 'bold'),
                             bg=COLORS['gradient_start'],
                             fg='white',
                             padx=15,
                             pady=5,
                             relief='raised',
                             bd=2)
        conn_label.pack(side='top', pady=5)
        
        # Mode indicator
        mode_indicator = tk.Label(status_frame,
                                 textvariable=self.current_mode,
                                 font=('Arial', 14, 'bold'),
                                 bg=COLORS['success'],
                                 fg='white',
                                 padx=20,
                                 pady=8,
                                 relief='raised',
                                 bd=2)
        mode_indicator.pack(side='top', pady=5)

    def create_dashboard_tab(self, notebook):
        """Create an ultra-visual dashboard"""
        dashboard_frame = ttk.Frame(notebook, style='Card.TFrame')
        notebook.add(dashboard_frame, text="🚀 LIVE DASHBOARD")
        
        # Main grid layout
        main_grid = ttk.Frame(dashboard_frame, style='Card.TFrame')
        main_grid.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Top row - Big data cards
        top_row = ttk.Frame(main_grid, style='Card.TFrame')
        top_row.pack(fill='x', pady=(0, 20))
        
        # Temperature card
        temp_card = self.create_awesome_card(top_row, "🌡️ TEMPERATURE", self.current_temp, "°C", COLORS['danger'])
        temp_card.pack(side='left', fill='both', expand=True, padx=(0, 15))
        
        # Speed card  
        speed_card = self.create_awesome_card(top_row, "💨 FAN SPEED", self.current_speed, "RPM", COLORS['accent'])
        speed_card.pack(side='left', fill='both', expand=True, padx=(0, 15))
        
        # Status card
        status_card = self.create_status_card(top_row)
        status_card.pack(side='left', fill='both', expand=True)
        
        # Bottom row - Graphs
        bottom_row = ttk.Frame(main_grid, style='Card.TFrame')
        bottom_row.pack(fill='both', expand=True)
        
        self.create_awesome_graphs(bottom_row)

    def create_awesome_card(self, parent, title, value_var, unit, color):
        """Create stunning data cards"""
        card = tk.Frame(parent, bg=COLORS['card_bg'], relief='raised', bd=3, padx=20, pady=20)
        
        # Title with icon
        title_label = tk.Label(card, text=title, font=('Arial', 16, 'bold'), 
                              bg=COLORS['card_bg'], fg=COLORS['dark'])
        title_label.pack(anchor='w', pady=(0, 15))
        
        # Big value display
        value_label = tk.Label(card, textvariable=value_var, 
                              font=('Arial', 42, 'bold'), 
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
        """Create a beautiful status card"""
        card = tk.Frame(parent, bg=COLORS['card_bg'], relief='raised', bd=3, padx=20, pady=20)
        
        tk.Label(card, text="⚡ SYSTEM STATUS", font=('Arial', 16, 'bold'), 
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 15))
        
        # Mode display
        mode_frame = tk.Frame(card, bg=COLORS['card_bg'])
        mode_frame.pack(fill='x', pady=10)
        
        tk.Label(mode_frame, text="MODE:", font=('Arial', 12, 'bold'), 
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(side='left')
        
        mode_display = tk.Label(mode_frame, textvariable=self.current_mode,
                               font=('Arial', 14, 'bold'), 
                               bg=COLORS['success'], fg='white',
                               padx=15, pady=5)
        mode_display.pack(side='right')
        
        # Quick actions
        action_frame = tk.Frame(card, bg=COLORS['card_bg'])
        action_frame.pack(fill='x', pady=20)
        
        tk.Button(action_frame, text="🔄 REFRESH", font=('Arial', 10, 'bold'),
                 bg=COLORS['accent'], fg='white', padx=20, pady=8,
                 command=self.force_refresh).pack(side='left', padx=(0, 10))
        
        tk.Button(action_frame, text="📊 REPORT", font=('Arial', 10, 'bold'),
                 bg=COLORS['purple'], fg='white', padx=20, pady=8,
                 command=self.generate_report).pack(side='left')
        
        return card

    def create_awesome_graphs(self, parent):
        """Create stunning graphs with proper layout"""
        graph_frame = tk.Frame(parent, bg=COLORS['card_bg'], relief='raised', bd=3, padx=15, pady=15)
        graph_frame.pack(fill='both', expand=True)
        
        tk.Label(graph_frame, text="📈 LIVE PERFORMANCE ANALYTICS", 
                font=('Arial', 16, 'bold'), bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 15))
        
        # Create modern matplotlib figure with proper subplot spacing
        plt.style.use('dark_background')
        self.fig, (self.ax1, self.ax2) = plt.subplots(2, 1, figsize=(12, 10))
        self.fig.patch.set_facecolor('#2C2C2C')
        
        # Add proper spacing between subplots
        plt.subplots_adjust(hspace=0.4)  # Increase vertical spacing between subplots
        
        self.canvas = FigureCanvasTkAgg(self.fig, graph_frame)
        self.canvas.get_tk_widget().pack(fill='both', expand=True)
        
        self.setup_awesome_plots()

    def setup_awesome_plots(self):
        """Setup plots with awesome styling and proper layout"""
        # Clear both axes
        self.ax1.clear()
        self.ax2.clear()
        
        # Dark theme for plots
        self.ax1.set_facecolor('#2C2C2C')
        self.ax2.set_facecolor('#2C2C2C')
        
        # Temperature plot - TOP
        self.ax1.set_title('🔥 TEMPERATURE TREND', fontsize=14, fontweight='bold', color='white', pad=20)
        self.ax1.set_ylabel('Temperature (°C)', fontweight='bold', color='white')
        self.ax1.tick_params(colors='white')
        self.ax1.grid(True, alpha=0.3, color='white')
        
        # Fan speed plot - BOTTOM  
        self.ax2.set_title('💨 FAN SPEED PERFORMANCE', fontsize=14, fontweight='bold', color='white', pad=20)
        self.ax2.set_ylabel('Speed (RPM)', fontweight='bold', color='white')
        self.ax2.set_xlabel('Time (seconds)', fontweight='bold', color='white')
        self.ax2.tick_params(colors='white')
        self.ax2.grid(True, alpha=0.3, color='white')
        
        # Show connection message instead of sample data
        if not self.temperature_data:
            self.ax1.text(0.5, 0.5, '🔌 Waiting for Arduino Connection...', 
                         horizontalalignment='center', verticalalignment='center',
                         transform=self.ax1.transAxes, fontsize=16, color='white',
                         bbox=dict(boxstyle="round,pad=0.3", facecolor=COLORS['dark'], alpha=0.7))
            
            self.ax2.text(0.5, 0.5, '📡 Connect to start data visualization', 
                         horizontalalignment='center', verticalalignment='center',
                         transform=self.ax2.transAxes, fontsize=16, color='white',
                         bbox=dict(boxstyle="round,pad=0.3", facecolor=COLORS['dark'], alpha=0.7))
        
        self.canvas.draw()

    def create_control_tab(self, notebook):
        """Create an amazing control panel"""
        control_frame = ttk.Frame(notebook, style='Card.TFrame')
        notebook.add(control_frame, text="🎮 CONTROL CENTER")
        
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
        """Create stunning mode control panel"""
        mode_panel = tk.Frame(parent, bg=COLORS['card_bg'], relief='raised', bd=3, padx=25, pady=25)
        mode_panel.pack(fill='both', expand=True)
        
        tk.Label(mode_panel, text="🤖 OPERATION MODES", font=('Arial', 18, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 20))
        
        # Mode description
        desc_text = """✨ Choose how you want to control your fan:

• 🤖 AUTO MODE: Smart temperature-based control
   - Fan adjusts automatically based on environment
   - Energy efficient and hands-free

• 🎮 MANUAL MODE: Full manual control  
   - You decide the exact fan speed
   - Perfect for specific cooling needs"""
        
        desc_label = tk.Label(mode_panel, text=desc_text, font=('Arial', 11),
                            bg=COLORS['card_bg'], fg=COLORS['dark'], justify='left')
        desc_label.pack(anchor='w', pady=(0, 30))
        
        # Big mode buttons
        button_frame = tk.Frame(mode_panel, bg=COLORS['card_bg'])
        button_frame.pack(fill='x')
        
        self.auto_btn = tk.Button(button_frame, text="🤖 ACTIVATE AUTO MODE", 
                                 font=('Arial', 14, 'bold'),
                                 bg=COLORS['success'], fg='white',
                                 padx=30, pady=15,
                                 command=lambda: self.set_mode("AUTO"))
        self.auto_btn.pack(fill='x', pady=10)
        
        self.manual_btn = tk.Button(button_frame, text="🎮 ACTIVATE MANUAL MODE", 
                                   font=('Arial', 14, 'bold'),
                                   bg=COLORS['warning'], fg=COLORS['dark'],
                                   padx=30, pady=15,
                                   command=lambda: self.set_mode("MANUAL"))
        self.manual_btn.pack(fill='x', pady=10)
        
        self.update_mode_buttons()

    def create_manual_control_panel(self, parent):
        """Create amazing manual control panel"""
        manual_panel = tk.Frame(parent, bg=COLORS['card_bg'], relief='raised', bd=3, padx=25, pady=25)
        manual_panel.pack(fill='both', expand=True)
        
        tk.Label(manual_panel, text="🎛️ MANUAL CONTROL", font=('Arial', 18, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 20))
        
        # Big speed display
        speed_display_frame = tk.Frame(manual_panel, bg=COLORS['card_bg'])
        speed_display_frame.pack(fill='x', pady=20)
        
        tk.Label(speed_display_frame, text="CURRENT SPEED:", font=('Arial', 16, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w')
        
        self.speed_display = tk.Label(speed_display_frame, textvariable=self.current_speed,
                                     font=('Arial', 48, 'bold'), bg=COLORS['card_bg'], fg=COLORS['accent'])
        self.speed_display.pack(anchor='w')
        
        tk.Label(speed_display_frame, text="/255 MAX", font=('Arial', 14),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w')
        
        # Awesome slider
        slider_frame = tk.Frame(manual_panel, bg=COLORS['card_bg'])
        slider_frame.pack(fill='x', pady=30)
        
        tk.Label(slider_frame, text="ADJUST FAN SPEED:", font=('Arial', 14, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w')
        
        self.speed_scale = tk.Scale(slider_frame, from_=0, to=255, orient='horizontal',
                                   length=400, sliderlength=30, width=25,
                                   bg=COLORS['card_bg'], fg=COLORS['dark'],
                                   troughcolor=COLORS['light'],
                                   highlightbackground=COLORS['card_bg'])
        self.speed_scale.set(128)
        self.speed_scale.pack(fill='x', pady=15)
        
        # Apply button
        self.apply_btn = tk.Button(manual_panel, text="⚡ APPLY SPEED SETTING", 
                                  font=('Arial', 14, 'bold'),
                                  bg=COLORS['purple'], fg='white',
                                  padx=30, pady=12,
                                  command=self.apply_manual_speed)
        self.apply_btn.pack(fill='x', pady=20)
        
        self.update_manual_controls()

    def create_analytics_tab(self, notebook):
        """Create beautiful analytics tab"""
        analytics_frame = ttk.Frame(notebook, style='Card.TFrame')
        notebook.add(analytics_frame, text="📊 ADVANCED ANALYTICS")
        
        analytics_content = tk.Frame(analytics_frame, bg=COLORS['card_bg'])
        analytics_content.pack(fill='both', expand=True, padx=30, pady=30)
        
        # Header
        tk.Label(analytics_content, text="📈 PERFORMANCE ANALYTICS", 
                font=('Arial', 22, 'bold'), bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 20))
        
        # Control buttons
        control_frame = tk.Frame(analytics_content, bg=COLORS['card_bg'])
        control_frame.pack(fill='x', pady=(0, 20))
        
        buttons = [
            ("📊 GENERATE REPORT", COLORS['success'], self.generate_report),
            ("💾 EXPORT DATA", COLORS['accent'], self.save_data),
            ("🔄 LIVE ANALYTICS", COLORS['purple'], self.live_analytics),
            ("🗑️ CLEAR DATA", COLORS['danger'], self.clear_data)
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
        welcome_msg = """
🚀 WELCOME TO SMART FAN CONTROL PRO!

📡 System Status: Initializing...
🔗 Connection: Waiting for Arduino
📊 Analytics: Ready to display data

💡 Tip: Connect to your Arduino and start monitoring
       real-time temperature and fan performance!

"""
        self.report_text.insert('1.0', welcome_msg)

    def create_settings_tab(self, notebook):
        """Create beautiful settings tab"""
        settings_frame = ttk.Frame(notebook, style='Card.TFrame')
        notebook.add(settings_frame, text="⚙️ SYSTEM SETTINGS")
        
        settings_content = tk.Frame(settings_frame, bg=COLORS['card_bg'])
        settings_content.pack(fill='both', expand=True, padx=30, pady=30)
        
        tk.Label(settings_content, text="🔧 SYSTEM CONFIGURATION", 
                font=('Arial', 22, 'bold'), bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 30))
        
        # Connection settings
        conn_frame = tk.Frame(settings_content, bg=COLORS['card_bg'], relief='raised', bd=3, padx=20, pady=20)
        conn_frame.pack(fill='x', pady=(0, 20))
        
        tk.Label(conn_frame, text="🔌 SERIAL CONNECTION", font=('Arial', 16, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 15))
        
        conn_controls = tk.Frame(conn_frame, bg=COLORS['card_bg'])
        conn_controls.pack(fill='x')
        
        tk.Label(conn_controls, text="COM Port:", font=('Arial', 12, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(side='left', padx=(0, 10))
        
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(conn_controls, textvariable=self.port_var, 
                                      state="readonly", width=15, font=('Arial', 11))
        self.port_combo.pack(side='left', padx=(0, 10))
        
        connect_btn = tk.Button(conn_controls, text="🔗 CONNECT", font=('Arial', 11, 'bold'),
                               bg=COLORS['success'], fg='white', padx=20, pady=8,
                               command=self.connect_serial)
        connect_btn.pack(side='left', padx=(0, 10))
        
        disconnect_btn = tk.Button(conn_controls, text="🔌 DISCONNECT", font=('Arial', 11, 'bold'),
                                  bg=COLORS['danger'], fg='white', padx=20, pady=8,
                                  command=self.disconnect_serial)
        disconnect_btn.pack(side='left')
        
        # System info
        info_frame = tk.Frame(settings_content, bg=COLORS['card_bg'], relief='raised', bd=3, padx=20, pady=20)
        info_frame.pack(fill='x')
        
        tk.Label(info_frame, text="ℹ️ ABOUT SMART FAN CONTROL PRO", font=('Arial', 16, 'bold'),
                bg=COLORS['card_bg'], fg=COLORS['dark']).pack(anchor='w', pady=(0, 15))
        
        info_text = """🌟 SMART FAN CONTROL PRO - PGT Project

🚀 FEATURES:
• Real-time temperature monitoring with DHT11
• AI-powered automatic fan control  
• Ultra-modern responsive interface
• Advanced data analytics & visualization
• Energy-efficient smart algorithms

🛠️ TECHNICAL SPECS:
• Microcontroller: ATmega328P (Arduino Uno)
• Sensor: DHT11 Temperature & Humidity  
• Communication: Serial UART @ 9600 baud
• Control: PWM-based speed regulation
• Interface: Premium Python Tkinter App

🎯 DEVELOPED FOR: Embedded Systems Excellence"""

        info_label = tk.Label(info_frame, text=info_text, font=('Arial', 10),
                             bg=COLORS['card_bg'], fg=COLORS['dark'], justify='left')
        info_label.pack(anchor='w')
        
        self.refresh_ports()

    def update_mode_buttons(self):
        """Update mode buttons with awesome styling"""
        if self.current_mode.get() == "🤖 AUTO":
            self.auto_btn.configure(bg=COLORS['success'], fg='white', state='normal')
            self.manual_btn.configure(bg='#E0E0E0', fg=COLORS['dark'], state='normal')
        else:
            self.auto_btn.configure(bg='#E0E0E0', fg=COLORS['dark'], state='normal')
            self.manual_btn.configure(bg=COLORS['warning'], fg=COLORS['dark'], state='normal')

    def update_manual_controls(self):
        """Update manual controls with awesome styling"""
        if self.current_mode.get() == "🎮 MANUAL":
            self.speed_scale.configure(state='normal', troughcolor=COLORS['accent'])
            self.apply_btn.configure(state='normal', bg=COLORS['purple'])
            self.speed_display.configure(fg=COLORS['accent'])
        else:
            self.speed_scale.configure(state='disabled', troughcolor='#CCCCCC')
            self.apply_btn.configure(state='disabled', bg='#CCCCCC')
            self.speed_display.configure(fg='#666666')

    # ========== BUTTON FUNCTIONALITY FIXES ==========
    
    def force_refresh(self):
        """Force refresh of data and plots - FIXED"""
        if self.connected:
            self.send_command("STATUS")
            messagebox.showinfo("Refresh", "Data refresh requested from Arduino")
        else:
            messagebox.showwarning("Not Connected", "Please connect to Arduino first")

    def live_analytics(self):
        """Live analytics button functionality - FIXED"""
        if self.connected:
            self.send_command("STATUS")
            self.update_plots()
            messagebox.showinfo("Live Analytics", "Live data monitoring activated")
        else:
            messagebox.showwarning("Not Connected", "Please connect to Arduino first")

    def generate_report(self):
        """Generate analytics report - FIXED"""
        try:
            if not self.temperature_data:
                self.report_text.delete('1.0', tk.END)
                self.report_text.insert('1.0', "No data available for report generation.")
                messagebox.showwarning("No Data", "No data available for report generation.")
                return
            
            report = f"""
📊 SMART FAN CONTROL - ANALYTICS REPORT
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{'='*50}

📈 DATA SUMMARY:
• Total Data Points: {len(self.temperature_data)}
• Temperature Range: {min(self.temperature_data):.1f}°C - {max(self.temperature_data):.1f}°C
• Average Temperature: {np.mean(self.temperature_data):.1f}°C
• Average Fan Speed: {np.mean(self.speed_data):.0f} RPM

🔥 TEMPERATURE STATISTICS:
• Current: {self.temperature_data[-1] if self.temperature_data else 0:.1f}°C
• Minimum: {min(self.temperature_data):.1f}°C
• Maximum: {max(self.temperature_data):.1f}°C
• Standard Deviation: {np.std(self.temperature_data):.2f}°C

💨 FAN PERFORMANCE:
• Current Speed: {self.speed_data[-1] if self.speed_data else 0} RPM
• Speed Range: {min(self.speed_data)} - {max(self.speed_data)} RPM
• Average Speed: {np.mean(self.speed_data):.0f} RPM

⚡ SYSTEM STATUS:
• Operation Mode: {self.current_mode.get()}
• Connection: {self.connection_status.get()}
• Data Collection: Active

💡 RECOMMENDATIONS:
• Maintain temperature between 20-30°C for optimal comfort
• Use AUTO mode for energy efficiency
• Monitor fan speed to prevent overheating

"""
            self.report_text.delete('1.0', tk.END)
            self.report_text.insert('1.0', report)
            messagebox.showinfo("Report Generated", "Analytics report has been generated successfully!")
            
        except Exception as e:
            messagebox.showerror("Report Error", f"Failed to generate report: {e}")

    # ========== SERIAL COMMUNICATION METHODS ==========
    
    def refresh_ports(self):
        """Refresh available COM ports - FIXED"""
        try:
            ports = [port.device for port in serial.tools.list_ports.comports()]
            self.port_combo['values'] = ports
            if ports:
                self.port_var.set(ports[0])
            else:
                self.port_var.set("No ports found")
        except Exception as e:
            print(f"Port refresh error: {e}")
            self.port_var.set("Error detecting ports")

    def connect_serial(self):
        """Connect to Arduino via serial port - FIXED"""
        try:
            port = self.port_var.get()
            if not port or port == "No ports found":
                messagebox.showerror("Error", "Please select a valid COM port")
                return
                
            self.ser = serial.Serial(port, 9600, timeout=1)
            time.sleep(2)  # Wait for connection to establish
            
            self.connected = True
            self.connection_status.set("🟢 CONNECTED")
            
            # Start reading data in a separate thread
            self.read_thread = threading.Thread(target=self.read_serial, daemon=True)
            self.read_thread.start()
            
            messagebox.showinfo("Success", f"Connected to {port}")
            
            # Send test command
            self.send_command("STATUS")
            
        except Exception as e:
            messagebox.showerror("Connection Error", f"Failed to connect: {str(e)}")
            self.connected = False
            self.connection_status.set("🔴 DISCONNECTED")

    def disconnect_serial(self):
        """Disconnect from Arduino"""
        if self.ser and self.ser.is_open:
            self.ser.close()
        self.connected = False
        self.connection_status.set("🔴 DISCONNECTED")
        messagebox.showinfo("Disconnected", "Serial connection closed")

    def read_serial(self):
        """Read data from Arduino in a separate thread"""
        while self.connected:
            try:
                if self.ser and self.ser.in_waiting > 0:
                    line = self.ser.readline().decode('utf-8').strip()
                    if line:
                        self.process_data(line)
            except Exception as e:
                print(f"Serial read error: {e}")
                time.sleep(0.1)
            time.sleep(0.1)

    def process_data(self, data):
        """Process incoming data from Arduino - FIXED for comma-separated format"""
        try:
            print(f"Raw data received: '{data}'")  # Debug line
            
            # Handle comma-separated format "temperature,humidity,speed"
            if ',' in data and data.strip():
                parts = data.strip().split(',')
                print(f"Split parts: {parts}")  # Debug: show the split parts
                
                if len(parts) >= 3:
                    temp = float(parts[0])
                    humidity = float(parts[1])
                    speed = int(parts[2])
                    
                    print(f"Parsed - Temp: {temp}, Humidity: {humidity}, Speed: {speed}")  # Debug
                    
                    # Update current values
                    self.current_temp.set(f"{temp:.1f}")
                    self.current_speed.set(f"{speed}")
                    
                    # Store data for plotting
                    current_time = time.time()
                    self.temperature_data.append(temp)
                    self.speed_data.append(speed)
                    self.timestamps.append(current_time)
                    
                    # Keep only last 100 data points
                    if len(self.temperature_data) > 100:
                        self.temperature_data.pop(0)
                        self.speed_data.pop(0)
                        self.timestamps.pop(0)
                    
                    # Update plots
                    self.update_plots()
                    
        except Exception as e:
            print(f"Data processing error: {e}")

    def send_command(self, command):
        """Send command to Arduino - FIXED"""
        if self.connected and self.ser:
            try:
                # Ensure command ends with newline
                if not command.endswith('\n'):
                    command += '\n'
                self.ser.write(command.encode('utf-8'))
                print(f"Command sent: '{command.strip()}'")  # Debug
            except Exception as e:
                print(f"Send command error: {e}")

    # ========== CONTROL METHODS ==========
    
    def set_mode(self, mode):
        """Set fan operation mode"""
        if mode == "AUTO":
            self.current_mode.set("🤖 AUTO")
            self.send_command("AUTO")
        else:
            self.current_mode.set("🎮 MANUAL")
            self.send_command("MANUAL")
        
        self.update_mode_buttons()
        self.update_manual_controls()

    def apply_manual_speed(self):
        """Apply manual speed setting"""
        if self.current_mode.get() == "🎮 MANUAL":
            speed = self.speed_scale.get()
            self.send_command(f"SPEED:{speed}")
            self.current_speed.set(f"{speed}")

    # ========== ANALYTICS METHODS ==========
    
    def save_data(self):
        """Save collected data to file"""
        try:
            filename = f"fan_control_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            data = {
                'timestamp': datetime.now().isoformat(),
                'temperature_data': self.temperature_data,
                'speed_data': self.speed_data,
                'timestamps': self.timestamps,
                'current_mode': self.current_mode.get(),
                'summary': {
                    'avg_temperature': np.mean(self.temperature_data) if self.temperature_data else 0,
                    'avg_speed': np.mean(self.speed_data) if self.speed_data else 0,
                    'data_points': len(self.temperature_data)
                }
            }
            
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2)
            
            messagebox.showinfo("Success", f"Data saved to {filename}")
            
        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save data: {e}")

    def clear_data(self):
        """Clear collected data"""
        if messagebox.askyesno("Confirm", "Clear all collected data?"):
            self.temperature_data.clear()
            self.speed_data.clear()
            self.timestamps.clear()
            self.update_plots()
            self.report_text.delete('1.0', tk.END)
            self.report_text.insert('1.0', "Data cleared successfully.\n")

    def update_plots(self):
        """Update the matplotlib plots with proper layout"""
        try:
            self.ax1.clear()
            self.ax2.clear()
            
            # Dark theme for plots
            self.ax1.set_facecolor('#2C2C2C')
            self.ax2.set_facecolor('#2C2C2C')
            
            if self.temperature_data:
                # Calculate relative time
                relative_time = [t - self.timestamps[0] for t in self.timestamps]
                
                # Temperature plot - TOP
                self.ax1.plot(relative_time, self.temperature_data, 
                             color=COLORS['danger'], linewidth=2, marker='o', markersize=3)
                self.ax1.set_title('🔥 TEMPERATURE TREND', fontsize=14, fontweight='bold', color='white', pad=20)
                self.ax1.set_ylabel('Temperature (°C)', fontweight='bold', color='white')
                self.ax1.tick_params(colors='white')
                self.ax1.grid(True, alpha=0.3, color='white')
                
                # Speed plot - BOTTOM
                self.ax2.plot(relative_time, self.speed_data,
                             color=COLORS['accent'], linewidth=2, marker='s', markersize=3)
                self.ax2.set_title('💨 FAN SPEED PERFORMANCE', fontsize=14, fontweight='bold', color='white', pad=20)
                self.ax2.set_ylabel('Speed (RPM)', fontweight='bold', color='white')
                self.ax2.set_xlabel('Time (seconds)', fontweight='bold', color='white')
                self.ax2.tick_params(colors='white')
                self.ax2.grid(True, alpha=0.3, color='white')
            else:
                # Show connection message on empty plots
                self.ax1.text(0.5, 0.5, '🔌 Waiting for Arduino Connection...', 
                             horizontalalignment='center', verticalalignment='center',
                             transform=self.ax1.transAxes, fontsize=16, color='white',
                             bbox=dict(boxstyle="round,pad=0.3", facecolor=COLORS['dark'], alpha=0.7))
                
                self.ax2.text(0.5, 0.5, '📡 Connect to start data visualization', 
                             horizontalalignment='center', verticalalignment='center',
                             transform=self.ax2.transAxes, fontsize=16, color='white',
                             bbox=dict(boxstyle="round,pad=0.3", facecolor=COLORS['dark'], alpha=0.7))
            
            # Add proper spacing between subplots
            plt.subplots_adjust(hspace=0.4)
            
            self.canvas.draw()
                
        except Exception as e:
            print(f"Plot update error: {e}")

    # ========== UTILITY METHODS ==========
    
    def auto_connect(self):
        """Try to auto-connect to Arduino"""
        ports = [port.device for port in serial.tools.list_ports.comports()]
        if ports:
            self.port_var.set(ports[0])
            # Uncomment the line below to enable auto-connect on startup
            # self.connect_serial()

def main():
    root = tk.Tk()
    
    # Center the window
    window_width = 1400
    window_height = 900
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    x = (screen_width - window_width) // 2
    y = (screen_height - window_height) // 2
    root.geometry(f"{window_width}x{window_height}+{x}+{y}")
    
    app = UltraFanControlApp(root)
    
    def on_closing():
        if app.ser and app.ser.is_open:
            app.ser.close()
        root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()