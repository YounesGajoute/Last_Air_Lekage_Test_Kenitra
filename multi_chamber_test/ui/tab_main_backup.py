#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Enhanced Main Tab module for the Multi-Chamber Test application.

This module provides the MainTab class with improved pressure gauges,
simplified timeline, and enhanced status display.

Key enhancements:
- Pressure gauges with target and threshold indicators
- Integer pressure display
- Timeline shows only leak test phase progress
- Simplified status display
"""

import tkinter as tk
from tkinter import ttk
import logging
import math
import time
from typing import List, Dict, Any, Optional
from datetime import datetime

from multi_chamber_test.config.constants import UI_COLORS, UI_FONTS, UI_DIMENSIONS, TEST_STATES, PRESSURE_DEFAULTS
from multi_chamber_test.core.test_manager import TestManager
from multi_chamber_test.config.settings import SettingsManager


class MainTab:
    """
    Enhanced main testing interface tab.
    
    This class implements the main testing screen with enhanced pressure gauges,
    simplified timeline, and improved status display.
    """
    
    def __init__(self, parent, test_manager: TestManager, settings_manager: SettingsManager):
        """
        Initialize the MainTab with the parent widget and TestManager.
        
        Args:
            parent: Parent widget (typically a Frame in main_window.py)
            test_manager: TestManager instance for test control
            settings_manager: SettingsManager instance for configuration
        """
        self.logger = logging.getLogger('MainTab')
        self._setup_logger()
       
        self.parent = parent
        self.test_manager = test_manager
        self.settings_manager = settings_manager
        
        # Register as observer for settings changes
        self.settings_manager.register_observer(self.on_setting_changed)

        # Store colors for easy access
        self.colors = UI_COLORS

        # Set up internal state variables
        self.test_running = False
        self.test_state = tk.StringVar(value="IDLE")
        self.current_reference = tk.StringVar(value="")
        self.barcode_var = tk.StringVar()
        
        # Set up variable traces
        self.test_state.trace_add('write', self._handle_state_change)
        
        # Setup TTK styles
        self._setup_styles()
        
        # Main container frame
        self.main_frame = ttk.Frame(parent)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Create UI components
        self.create_status_section()
        self.create_reference_section()
        self.create_chamber_gauges()
        self.create_timeline()
        self.create_control_buttons()
        
        # Register callbacks with test manager
        self.test_manager.set_callbacks(
            status_callback=self.update_status,
            progress_callback=self.update_progress,
            result_callback=self.show_test_results
        )
        
        # Initialize the UI with current test state
        self.update_all()
        
        # Schedule regular UI updates
        self._start_ui_updates()
    
    def _setup_logger(self):
        """Configure logging for the main tab."""
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        
        if not self.logger.handlers:
            self.logger.addHandler(handler)
        
        self.logger.setLevel(logging.INFO)
    
    def _setup_styles(self):
        """Setup TTK styles for the interface."""
        style = ttk.Style()
        
        # Card frame style
        style.configure(
            'Card.TFrame',
            background=UI_COLORS['BACKGROUND'],
            relief='solid',
            borderwidth=1,
            bordercolor=UI_COLORS['BORDER']
        )
        
        # Status background styles
        style.configure(
            'StatusBg.TFrame',
            background=UI_COLORS['STATUS_BG']
        )
        style.configure(
            'StatusRunning.TFrame',
            background=UI_COLORS['PRIMARY']
        )
        style.configure(
            'StatusWarning.TFrame',
            background=UI_COLORS['WARNING']
        )
        style.configure(
            'StatusSuccess.TFrame',
            background=UI_COLORS['SUCCESS']
        )
        style.configure(
            'StatusError.TFrame',
            background=UI_COLORS['ERROR']
        )
        
        # Text styles
        style.configure(
            'CardTitle.TLabel',
            background=UI_COLORS['BACKGROUND'],
            foreground=UI_COLORS['PRIMARY'],
            font=UI_FONTS['HEADER']
        )
        style.configure(
            'CardText.TLabel',
            background=UI_COLORS['BACKGROUND'],
            foreground=UI_COLORS['TEXT_PRIMARY'],
            font=UI_FONTS['LABEL']
        )
        style.configure(
            'Status.TLabel',
            background=UI_COLORS['STATUS_BG'],
            foreground=UI_COLORS['TEXT_PRIMARY'],
            font=UI_FONTS['SUBHEADER']
        )
        style.configure(
            'StatusRunning.TLabel',
            background=UI_COLORS['PRIMARY'],
            foreground=UI_COLORS['SECONDARY'],
            font=UI_FONTS['SUBHEADER']
        )
        style.configure(
            'StatusWarning.TLabel',
            background=UI_COLORS['WARNING'],
            foreground=UI_COLORS['SECONDARY'],
            font=UI_FONTS['SUBHEADER']
        )
        style.configure(
            'StatusSuccess.TLabel',
            background=UI_COLORS['SUCCESS'],
            foreground=UI_COLORS['SECONDARY'],
            font=UI_FONTS['SUBHEADER']
        )
        style.configure(
            'StatusError.TLabel',
            background=UI_COLORS['ERROR'],
            foreground=UI_COLORS['SECONDARY'],
            font=UI_FONTS['SUBHEADER']
        )
        style.configure(
            'GaugeTitle.TLabel',
            background=UI_COLORS['BACKGROUND'],
            foreground=UI_COLORS['TEXT_PRIMARY'],
            font=UI_FONTS['SUBHEADER'],
            anchor='center'
        )
        style.configure(
            'Value.TLabel',
            background=UI_COLORS['BACKGROUND'],
            foreground=UI_COLORS['PRIMARY'],
            font=UI_FONTS['VALUE']
        )
        
        # Button styles
        style.configure(
            'Action.TButton',
            font=UI_FONTS['BUTTON'],
            background=UI_COLORS['PRIMARY'],
            foreground=UI_COLORS['SECONDARY']
        )
        style.map(
            'Action.TButton',
            background=[('active', UI_COLORS['PRIMARY'])],
            foreground=[('active', UI_COLORS['SECONDARY'])]
        )
        
        style.configure(
            'Warning.TButton',
            font=UI_FONTS['BUTTON'],
            background=UI_COLORS['ERROR'],
            foreground=UI_COLORS['SECONDARY']
        )
        style.map(
            'Warning.TButton',
            background=[('active', UI_COLORS['ERROR'])],
            foreground=[('active', UI_COLORS['SECONDARY'])]
        )
    
    def create_status_section(self):
        """Create the status display section."""
        status_frame = ttk.Frame(self.main_frame, style='Card.TFrame')
        status_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Status message with colored background
        status_container = ttk.Frame(status_frame, padding=15)
        status_container.pack(fill=tk.X, pady=(0, 10))
        
        # Status message with dynamic background
        self.status_bg_frame = ttk.Frame(
            status_container,
            style='StatusBg.TFrame',
            padding=10
        )
        self.status_bg_frame.pack(fill=tk.X)
        
        self.status_label = ttk.Label(
            self.status_bg_frame,
            text=TEST_STATES["IDLE"],
            style='Status.TLabel',
            anchor=tk.CENTER
        )
        self.status_label.pack(fill=tk.X)
    
    def create_reference_section(self):
        """Create the reference selection and barcode scanning section."""
        self.ref_frame = ttk.Frame(self.main_frame, style='Card.TFrame')
        self.ref_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Get the current test mode from settings
        test_mode = self.settings_manager.get_setting('test_mode', "reference")
        
        # Title
        ttk.Label(
            self.ref_frame,
            text="Test Reference",
            style='CardTitle.TLabel'
        ).pack(anchor=tk.W, padx=15, pady=(10, 0))
        
        # Description text about the current mode
        description_frame = ttk.Frame(self.ref_frame, padding=(15, 10))
        description_frame.pack(fill=tk.X)
        
        description_text = "Scan a barcode to load test parameters." if test_mode == "reference" else "Using chamber parameters from settings."
        
        ttk.Label(
            description_frame,
            text=description_text,
            style='CardText.TLabel'
        ).pack(anchor=tk.W, pady=(5, 0))
        
        # Reference barcode section (only shown in reference mode)
        if test_mode == "reference":
            self.barcode_frame = ttk.Frame(self.ref_frame, padding=(15, 5, 15, 10))
            self.barcode_frame.pack(fill=tk.X)
            
            self.ref_label = ttk.Label(
                self.barcode_frame,
                text="Scan Reference Barcode:",
                style='CardText.TLabel'
            )
            self.ref_label.pack(side=tk.LEFT, padx=(0, 10))
            
            self.barcode_entry = ttk.Entry(
                self.barcode_frame,
                textvariable=self.barcode_var,
                width=30,
                font=UI_FONTS['VALUE']
            )
            self.barcode_entry.pack(side=tk.LEFT, padx=(0, 10), fill=tk.X, expand=True)
            
            # Bind Return key to handle barcode scan
            self.barcode_entry.bind('<Return>', self.handle_barcode_scan)
            
            # Set focus to barcode entry for immediate scanning
            self.barcode_entry.focus_set()
        
        # Current reference display (initially hidden)
        self.ref_display_frame = ttk.Frame(self.ref_frame, padding=(15, 5, 15, 10))
        # Don't pack yet - controlled by reference value
        
        ttk.Label(
            self.ref_display_frame,
            text="Current Reference:",
            style='CardText.TLabel'
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        self.ref_value_label = ttk.Label(
            self.ref_display_frame,
            textvariable=self.current_reference,
            style='Value.TLabel'
        )
        self.ref_value_label.pack(side=tk.LEFT, padx=(0, 10))
        
        # Show current reference if available
        if self.current_reference.get():
            self.ref_display_frame.pack(fill=tk.X)
    
    def create_chamber_gauges(self):
        """Create the enhanced pressure gauges for all chambers."""
        # Main container for all gauges
        gauges_container = ttk.Frame(self.main_frame, style='Card.TFrame')
        gauges_container.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Title
        ttk.Label(
            gauges_container,
            text="Chamber Pressure Monitoring",
            style='CardTitle.TLabel'
        ).pack(anchor=tk.W, padx=15, pady=(10, 0))
        
        # Gauge content frame
        self.gauges_frame = ttk.Frame(gauges_container, padding=15)
        self.gauges_frame.pack(fill=tk.BOTH, expand=True)
        
        # Configure grid columns to be equal width
        self.gauges_frame.columnconfigure(0, weight=1)
        self.gauges_frame.columnconfigure(1, weight=1)
        self.gauges_frame.columnconfigure(2, weight=1)
        
        # Create enhanced gauges for each chamber
        self.chamber_frames = []
        self.pressure_gauges = []
        
        for i in range(3):
            # Gauge frame
            chamber_frame = ttk.Frame(self.gauges_frame)
            chamber_frame.grid(row=0, column=i, sticky='nsew', padx=10)
            
            # Chamber title
            ttk.Label(
                chamber_frame,
                text=f"Chamber {i+1}",
                style='GaugeTitle.TLabel'
            ).pack(pady=(0, 5))
            
            # Pressure gauge (Canvas)
            gauge_canvas = tk.Canvas(
                chamber_frame,
                width=UI_DIMENSIONS['GAUGE_SIZE'],
                height=UI_DIMENSIONS['GAUGE_SIZE'],
                bg=UI_COLORS['BACKGROUND'],
                highlightthickness=0
            )
            gauge_canvas.pack(pady=5)
            
            # Store references
            self.chamber_frames.append(chamber_frame)
            self.pressure_gauges.append(gauge_canvas)
            
            # Initial draw - initialize the enhanced gauge
            self.initialize_enhanced_pressure_gauge(i, enabled=True)
    
    def create_timeline(self):
        """Create the simplified test timeline visualization."""
        timeline_frame = ttk.Frame(self.main_frame, style='Card.TFrame')
        timeline_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Title
        ttk.Label(
            timeline_frame,
            text="Leak Test Progress",
            style='CardTitle.TLabel'
        ).pack(anchor=tk.W, padx=15, pady=(10, 0))
        
        # Timeline content
        timeline_content = ttk.Frame(timeline_frame, padding=15)
        timeline_content.pack(fill=tk.X)
        
        # Timeline canvas
        self.timeline_canvas = tk.Canvas(
            timeline_content,
            height=UI_DIMENSIONS['TIMELINE_HEIGHT'],
            bg=UI_COLORS['BACKGROUND'],
            highlightthickness=0
        )
        self.timeline_canvas.pack(fill=tk.X, expand=True)
        
        # Initial draw
        self.draw_simplified_timeline(0, 0)
    
    def create_control_buttons(self):
        """Create the test control buttons."""
        buttons_frame = ttk.Frame(self.main_frame, style='Card.TFrame')
        buttons_frame.pack(fill=tk.X)
        
        # Button container with padding
        button_container = ttk.Frame(buttons_frame, padding=15)
        button_container.pack(fill=tk.X)
        
        # Start Test button
        self.start_button = ttk.Button(
            button_container,
            text="Start Test",
            command=self.start_test,
            style='Action.TButton',
            width=UI_DIMENSIONS['BUTTON_WIDTH']
        )
        self.start_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # Stop Test button (initially disabled)
        self.stop_button = ttk.Button(
            button_container,
            text="Stop Test",
            command=self.stop_test,
            style='Warning.TButton',
            width=UI_DIMENSIONS['BUTTON_WIDTH'],
            state='disabled'
        )
        self.stop_button.pack(side=tk.LEFT)
    
    def _handle_state_change(self, *args):
        """Handle changes in test state with proper UI updates."""
        state = self.test_state.get()
        
        # Update status label based on state
        if state in TEST_STATES:
            self.status_label.config(text=TEST_STATES[state])
        
        # Update status colors based on state
        if state == "IDLE":
            self.status_bg_frame.configure(style='StatusBg.TFrame')
            self.status_label.configure(style='Status.TLabel')
        elif state in ["FILLING", "REGULATING", "STABILIZING", "TESTING"]:
            self.status_bg_frame.configure(style='StatusRunning.TFrame')
            self.status_label.configure(style='StatusRunning.TLabel')
        elif state == "EMPTYING":
            self.status_bg_frame.configure(style='StatusWarning.TFrame')
            self.status_label.configure(style='StatusWarning.TLabel')
        elif state == "COMPLETE":
            self.status_bg_frame.configure(style='StatusSuccess.TFrame')
            self.status_label.configure(style='StatusSuccess.TLabel')
        elif state == "ERROR":
            self.status_bg_frame.configure(style='StatusError.TFrame')
            self.status_label.configure(style='StatusError.TLabel')
        
        # Update button states based on test state
        if state in ["IDLE", "COMPLETE", "ERROR"]:
            self.start_button.config(state='normal')
            self.stop_button.config(state='disabled')
            self.test_running = False
        else:
            self.start_button.config(state='disabled')
            self.stop_button.config(state='normal')
            self.test_running = True
    
    def handle_barcode_scan(self, event=None):
        """Handle barcode scanner input."""
        barcode = self.barcode_var.get().strip()
        if not barcode:
            self.logger.warning("Empty barcode scanned")
            return
        
        # Try to load the reference
        success = self.test_manager.set_test_mode("reference", barcode)
        
        if success:
            # Update UI
            self.current_reference.set(barcode)
            self.ref_display_frame.pack(fill=tk.X)
            
            # Clear barcode field for next scan
            self.barcode_var.set("")
            
            # Show success message
            self.update_status("IDLE", f"Reference {barcode} loaded successfully")
        else:
            # Show error and clear field
            self.barcode_var.set("")
            self.update_status("ERROR", f"Reference {barcode} not found or invalid")
    
    def initialize_enhanced_pressure_gauge(self, chamber_index: int, target: float = None, 
                                         threshold: float = None, tolerance: float = None, 
                                         enabled: bool = True):
        """Initialize the enhanced pressure gauge with target and threshold indicators."""
        canvas = self.pressure_gauges[chamber_index]
        canvas.delete("all")  # Clear the canvas completely for initialization
        
        # Get chamber state from test manager for default values if needed
        chamber_state = self.test_manager.chamber_states[chamber_index]
        chamber_target = target if target is not None else chamber_state.pressure_target
        chamber_threshold = threshold if threshold is not None else chamber_state.pressure_threshold
        chamber_tolerance = tolerance if tolerance is not None else chamber_state.pressure_tolerance
        chamber_enabled = enabled if enabled is not None else chamber_state.enabled
        
        # Constants for gauge dimensions
        GAUGE_SIZE = UI_DIMENSIONS['GAUGE_SIZE']
        CENTER_X, CENTER_Y = GAUGE_SIZE // 2, GAUGE_SIZE // 2
        RADIUS = (GAUGE_SIZE // 2) - 15
        INNER_RADIUS = RADIUS - 25
        MAX_PRESSURE = PRESSURE_DEFAULTS['MAX_PRESSURE']
        
        # Draw gauge background
        background_color = UI_COLORS['BACKGROUND'] if chamber_enabled else '#F5F5F5'
        canvas.create_oval(
            CENTER_X - RADIUS,
            CENTER_Y - RADIUS,
            CENTER_X + RADIUS,
            CENTER_Y + RADIUS,
            fill=background_color,
            outline=UI_COLORS['BORDER'],
            width=2,
            tags=("static", "background")
        )
        
        # Skip the rest if chamber is disabled
        if not chamber_enabled:
            canvas.create_text(
                CENTER_X,
                CENTER_Y - 10,
                text="Disabled",
                font=UI_FONTS['SUBHEADER'],
                fill=UI_COLORS['TEXT_SECONDARY'],
                tags=("static", "disabled_text")
            )
            return
        
        # Draw tolerance zone background
        tolerance_start = chamber_target - chamber_tolerance
        tolerance_end = chamber_target + chamber_tolerance
        tolerance_start_angle = 150 - (tolerance_start * 300 / MAX_PRESSURE)
        tolerance_end_angle = 150 - (tolerance_end * 300 / MAX_PRESSURE)
        
        canvas.create_arc(
            CENTER_X - RADIUS,
            CENTER_Y - RADIUS,
            CENTER_X + RADIUS,
            CENTER_Y + RADIUS,
            start=tolerance_start_angle,
            extent=tolerance_end_angle - tolerance_start_angle,
            fill='#E8F5E9',  # Light green background for tolerance zone
            outline='',
            tags=("static", "tolerance_zone")
        )
        
        # Draw main scale arc
        canvas.create_arc(
            CENTER_X - RADIUS,
            CENTER_Y - RADIUS,
            CENTER_X + RADIUS,
            CENTER_Y + RADIUS,
            start=150,
            extent=-300,
            style=tk.ARC,
            outline=UI_COLORS['BORDER'],
            width=14,
            tags=("static", "scale_arc")
        )
        
        # Draw scale markers and labels
        for i in range(0, MAX_PRESSURE + 1, 100):
            angle = 150 - (i * 300 / MAX_PRESSURE)
            radian = math.radians(angle)
            
            # Draw major tick marks
            cos_val = math.cos(radian)
            sin_val = math.sin(radian)
            
            canvas.create_line(
                CENTER_X + INNER_RADIUS * cos_val,
                CENTER_Y - INNER_RADIUS * sin_val,
                CENTER_X + RADIUS * cos_val,
                CENTER_Y - RADIUS * sin_val,
                fill=UI_COLORS['TEXT_PRIMARY'],
                width=3,
                tags=("static", "scale_marker")
            )
            
            # Draw label
            label_radius = INNER_RADIUS - 22
            canvas.create_text(
                CENTER_X + label_radius * cos_val,
                CENTER_Y - label_radius * sin_val,
                text=str(i),
                font=UI_FONTS['GAUGE_UNIT'],
                fill=UI_COLORS['TEXT_PRIMARY'],
                tags=("static", "scale_label")
            )
        
        # Draw pointer pivot
        canvas.create_oval(
            CENTER_X - 5,
            CENTER_Y - 5,
            CENTER_X + 5,
            CENTER_Y + 5,
            fill=UI_COLORS['PRIMARY'],
            outline="",
            tags=("static", "pivot")
        )
        
        # Add enhanced target marker (green triangle)
        target_angle = 150 - (chamber_target * 300 / MAX_PRESSURE)
        target_radian = math.radians(target_angle)
        cos_val = math.cos(target_radian)
        sin_val = math.sin(target_radian)
        
        # Create triangle points for the target marker
        triangle_size = 12
        p1_x = CENTER_X + (RADIUS + 8) * cos_val
        p1_y = CENTER_Y - (RADIUS + 8) * sin_val
        p2_x = CENTER_X + (RADIUS - triangle_size) * cos_val - triangle_size * sin_val
        p2_y = CENTER_Y - (RADIUS - triangle_size) * sin_val - triangle_size * cos_val
        p3_x = CENTER_X + (RADIUS - triangle_size) * cos_val + triangle_size * sin_val
        p3_y = CENTER_Y - (RADIUS - triangle_size) * sin_val + triangle_size * cos_val
        
        canvas.create_polygon(
            p1_x, p1_y, p2_x, p2_y, p3_x, p3_y,
            fill=UI_COLORS['SUCCESS'],
            outline='darkgreen',
            width=2,
            tags=("static", "target_marker")
        )
        
        # Add enhanced threshold marker (red triangle)
        threshold_angle = 150 - (chamber_threshold * 300 / MAX_PRESSURE)
        threshold_radian = math.radians(threshold_angle)
        cos_val = math.cos(threshold_radian)
        sin_val = math.sin(threshold_radian)
        
        # Create triangle points for the threshold marker
        p1_x = CENTER_X + (RADIUS + 8) * cos_val
        p1_y = CENTER_Y - (RADIUS + 8) * sin_val
        p2_x = CENTER_X + (RADIUS - triangle_size) * cos_val - triangle_size * sin_val
        p2_y = CENTER_Y - (RADIUS - triangle_size) * sin_val - triangle_size * cos_val
        p3_x = CENTER_X + (RADIUS - triangle_size) * cos_val + triangle_size * sin_val
        p3_y = CENTER_Y - (RADIUS - triangle_size) * sin_val + triangle_size * cos_val
        
        canvas.create_polygon(
            p1_x, p1_y, p2_x, p2_y, p3_x, p3_y,
            fill=UI_COLORS['ERROR'],
            outline='darkred',
            width=2,
            tags=("static", "threshold_marker")
        )
        
        # Draw unit text
        canvas.create_text(
            CENTER_X,
            CENTER_Y + 40,
            text="mbar",
            font=UI_FONTS['GAUGE_UNIT'],
            fill=UI_COLORS['TEXT_SECONDARY'],
            tags=("static", "unit_text")
        )
    
    def update_gauge_display(self, chamber_index: int, current_pressure: float = 0.0):
        """Update the dynamic parts of the enhanced pressure gauge display."""
        try:
            canvas = self.pressure_gauges[chamber_index]
            
            # Get chamber state for enabled status
            chamber_state = self.test_manager.chamber_states[chamber_index]
            chamber_enabled = chamber_state.enabled
            
            # Skip update if chamber is disabled
            if not chamber_enabled:
                return
                
            # Get dimensions
            GAUGE_SIZE = UI_DIMENSIONS['GAUGE_SIZE']
            CENTER_X, CENTER_Y = GAUGE_SIZE // 2, GAUGE_SIZE // 2
            RADIUS = (GAUGE_SIZE // 2) - 15
            MAX_PRESSURE = PRESSURE_DEFAULTS['MAX_PRESSURE']
            
            # Constrain pressure value to valid range for display
            display_pressure = max(0, min(current_pressure, MAX_PRESSURE))
            
            # Calculate pointer angle from pressure value
            angle = 150 - (display_pressure * 300 / MAX_PRESSURE)
            radian = math.radians(angle)
            cos_val = math.cos(radian)
            sin_val = math.sin(radian)
            
            # Remove previous dynamic elements
            canvas.delete("dynamic")
            
            # Draw pointer line
            pointer_length = RADIUS - 20
            canvas.create_line(
                CENTER_X, CENTER_Y,
                CENTER_X + pointer_length * cos_val,
                CENTER_Y - pointer_length * sin_val,
                fill=UI_COLORS['PRIMARY'],
                width=4,
                tags=("dynamic", "pointer")
            )
            
            # Draw digital value display as integer
            display_value = int(round(current_pressure))
            canvas.create_text(
                CENTER_X,
                CENTER_Y + 20,
                text=f"{display_value}",
                font=UI_FONTS['VALUE'],
                fill=UI_COLORS['PRIMARY'],
                tags=("dynamic", "pressure_value")
            )
            
        except Exception as e:
            self.logger.error(f"Error updating gauge display: {e}")
    
    def draw_simplified_timeline(self, current_time: float, total_time: float):
        """Draw the simplified test timeline visualization for leak test only."""
        canvas = self.timeline_canvas
        canvas.delete("all")  # Clear previous drawing
        
        # Get canvas dimensions
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        
        # Use default width if not yet packed
        if width < 10:
            width = 600
        
        # Timeline constants
        padding = 20
        bar_height = height // 2
        
        # Draw timeline background
        canvas.create_rectangle(
            padding, height // 2 - bar_height // 2,
            width - padding, height // 2 + bar_height // 2,
            fill=UI_COLORS['BACKGROUND_ALT'],
            outline=UI_COLORS['BORDER'],
            width=1
        )
        
        # Calculate progress proportion
        if total_time > 0:
            progress = min(1.0, current_time / total_time)
        else:
            progress = 0
            
        # Draw progress fill
        progress_width = (width - 2 * padding) * progress
        if progress_width > 0:
            canvas.create_rectangle(
                padding, height // 2 - bar_height // 2,
                padding + progress_width, height // 2 + bar_height // 2,
                fill=UI_COLORS['PRIMARY'],
                outline="",
            )
        
        # Draw labels
        # Start time
        canvas.create_text(
            padding, height // 2 + bar_height // 2 + 15,
            text="0:00",
            font=UI_FONTS['LABEL'],
            fill=UI_COLORS['TEXT_PRIMARY'],
            anchor='w'
        )
        
        # End time (test duration)
        if total_time > 0:
            minutes, seconds = divmod(int(total_time), 60)
            time_text = f"{minutes}:{seconds:02d}"
        else:
            # Use configured test duration
            test_duration = getattr(self.test_manager, 'test_duration', 300)
            minutes, seconds = divmod(int(test_duration), 60)
            time_text = f"{minutes}:{seconds:02d}"
            
        canvas.create_text(
            width - padding, height // 2 + bar_height // 2 + 15,
            text=time_text,
            font=UI_FONTS['LABEL'],
            fill=UI_COLORS['TEXT_PRIMARY'],
            anchor='e'
        )
        
        # Current time
        if current_time > 0:
            minutes, seconds = divmod(int(current_time), 60)
            time_text = f"{minutes}:{seconds:02d}"
            
            # Position the current time text
            text_x = padding + progress_width
            # Ensure it stays within bounds
            text_x = max(padding + 30, min(text_x, width - padding - 30))
            
            canvas.create_text(
                text_x, height // 2 - bar_height // 2 - 5,
                text=time_text,
                font=UI_FONTS['VALUE'],
                fill=UI_COLORS['PRIMARY'],
                anchor='s'
            )
    
    def update_progress(self, current_time: float, total_time: float, progress_info: Dict = None):
        """Update the test progress display - only for leak test phase."""
        # Only update timeline during the actual leak test phase
        if progress_info and progress_info.get('phase') == 'testing':
            # Update timeline with leak test progress
            test_duration = getattr(self.test_manager, 'test_duration', total_time)
            self.draw_simplified_timeline(current_time, test_duration)
        else:
            # Clear timeline for non-testing phases
            self.draw_simplified_timeline(0, 0)
    
    def update_status(self, state: str, message: str = None):
        """Update the test status display with direct test manager messages."""
        # Update state variable (will trigger _handle_state_change)
        self.test_state.set(state)
        
        # Update status message directly from test manager if provided
        if message and hasattr(self, 'status_label'):
            self.status_label.config(text=message)
    
    def start_test(self):
        """Start the test."""
        # First check if reference is required but not set
        test_mode = self.settings_manager.get_setting('test_mode', "reference")
        if test_mode == "reference" and not self.current_reference.get():
            self.update_status("ERROR", "Please scan a reference barcode before starting the test")
            return
        
        # Call the test manager to start the test
        success = self.test_manager.start_test()
        
        if success:
            # Update UI for test running state
            self.test_running = True
            self.update_status("FILLING", "Test started - filling chambers")
        else:
            self.update_status("ERROR", "Failed to start test - check connections")
    
    def stop_test(self):
        """Stop the test."""
        # Call test manager to stop the test
        self.test_manager.stop_test()
        
        # Update UI
        self.update_status("IDLE", "Test stopped by user")
    
    def show_test_results(self, overall_result: bool, chamber_results: List[Dict[str, Any]]):
        """Display test results after completion."""
        # Update status with result
        result_text = "PASS" if overall_result else "FAIL"
        self.update_status(
            "COMPLETE" if overall_result else "ERROR",
            f"Test Complete - {result_text}"
        )
        
        # Create a results frame if it doesn't exist
        if not hasattr(self, 'results_frame'):
            self.results_frame = ttk.Frame(self.main_frame, style='Card.TFrame')
            self.results_frame.pack(fill=tk.X, pady=(0, 10))
        else:
            # Clear previous results
            for widget in self.results_frame.winfo_children():
                widget.destroy()
        
        # Add overall result at the top
        result_bg_color = UI_COLORS['SUCCESS'] if overall_result else UI_COLORS['ERROR']
        result_text_color = UI_COLORS['SECONDARY']
        
        result_frame = ttk.Frame(self.results_frame)
        result_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Add colored background for overall result
        canvas = tk.Canvas(
            result_frame,
            height=60,
            background=result_bg_color,
            highlightthickness=0
        )
        canvas.pack(fill=tk.X)
        
        # Add result text
        result_label = ttk.Label(
            canvas,
            text=f"TEST {result_text}",
            foreground=result_text_color,
            background=result_bg_color,
            font=('Helvetica', 24, 'bold')
        )
        result_label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        # Add chamber results
        content_frame = ttk.Frame(self.results_frame, padding=20)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        for i, result in enumerate(chamber_results):
            # Skip disabled chambers
            if not result.get('enabled', True):
                continue
                
            # Create a frame for this chamber's results
            chamber_frame = ttk.Frame(content_frame)
            chamber_frame.pack(fill=tk.X, pady=(0, 10))
            
            # Chamber title
            ttk.Label(
                chamber_frame,
                text=f"Chamber {i+1}",
                font=UI_FONTS['SUBHEADER']
            ).pack(anchor=tk.W)
            
            # Chamber result details
            details_frame = ttk.Frame(chamber_frame)
            details_frame.pack(fill=tk.X, padx=20)
            
            # Chamber target and actual pressure
            ttk.Label(
                details_frame,
                text="Target Pressure:",
                font=UI_FONTS['LABEL']
            ).grid(row=0, column=0, sticky=tk.W, pady=2)
            
            ttk.Label(
                details_frame,
                text=f"{int(round(result.get('target_pressure', 0)))} mbar",
                font=UI_FONTS['VALUE']
            ).grid(row=0, column=1, sticky=tk.W, padx=10, pady=2)
            
            ttk.Label(
                details_frame,
                text="Actual Pressure:",
                font=UI_FONTS['LABEL']
            ).grid(row=1, column=0, sticky=tk.W, pady=2)
            
            ttk.Label(
                details_frame,
                text=f"{int(round(result.get('actual_pressure', 0)))} mbar",
                font=UI_FONTS['VALUE']
            ).grid(row=1, column=1, sticky=tk.W, padx=10, pady=2)
            
            # Chamber result
            chamber_result = result.get('result', False)
            result_color = UI_COLORS['SUCCESS'] if chamber_result else UI_COLORS['ERROR']
            
            ttk.Label(
                details_frame,
                text="Result:",
                font=UI_FONTS['LABEL']
            ).grid(row=2, column=0, sticky=tk.W, pady=2)
            
            ttk.Label(
                details_frame,
                text="PASS" if chamber_result else "FAIL",
                foreground=result_color,
                font=UI_FONTS['VALUE']
            ).grid(row=2, column=1, sticky=tk.W, padx=10, pady=2)
        
        # Add print button at the bottom if printer available
        button_frame = ttk.Frame(content_frame)
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        if hasattr(self.test_manager, 'printer_manager'):
            ttk.Button(
                button_frame,
                text="Print Results",
                command=lambda: self._print_results(overall_result, chamber_results),
                width=15
            ).pack(side=tk.RIGHT)
    
    def _print_results(self, overall_result: bool, chamber_results: List[Dict[str, Any]]):
        """Print test results."""
        try:
            # Format results for printing
            result_text = []
            result_text.append("=== TEST RESULTS ===")
            result_text.append(f"Overall Result: {'PASS' if overall_result else 'FAIL'}")
            result_text.append(f"Date/Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            result_text.append("")
            
            # Add reference if in reference mode
            test_mode = self.settings_manager.get_setting('test_mode', "reference")
            if test_mode == "reference" and self.current_reference.get():
                result_text.append(f"Reference: {self.current_reference.get()}")
                result_text.append("")
            
            # Add chamber results
            for i, result in enumerate(chamber_results):
                # Skip disabled chambers
                if not result.get('enabled', True):
                    continue
                    
                result_text.append(f"Chamber {i+1}:")
                result_text.append(f"  Target: {int(round(result.get('target_pressure', 0)))} mbar")
                result_text.append(f"  Actual: {int(round(result.get('actual_pressure', 0)))} mbar")
                result_text.append(f"  Result: {'PASS' if result.get('result', False) else 'FAIL'}")
                result_text.append("")
            
            # Print the results
            self.test_manager.printer_manager.print_text("\n".join(result_text))
            
            self.update_status(
                "COMPLETE" if overall_result else "ERROR", 
                "Test results sent to printer"
            )
        
        except Exception as e:
            self.logger.error(f"Error printing results: {e}")
            self.update_status("ERROR", f"Failed to print results: {str(e)}")
    
    def update_all(self):
        """Update all UI elements with current data."""
        # Update chamber displays
        for i in range(3):
            self.update_chamber_display(i)
            
        # Check if we have any existing test state to display
        if hasattr(self.test_manager, 'state'):
            current_state = self.test_manager.state
            self.update_status(current_state)
            
        # Check if we have a loaded reference
        if hasattr(self.test_manager, 'reference') and self.test_manager.reference:
            self.current_reference.set(self.test_manager.reference)
            if hasattr(self, 'ref_display_frame'):
                self.ref_display_frame.pack(fill=tk.X)
    
    def update_chamber_display(self, chamber_index: int):
        """Update a specific chamber's display with current data."""
        # Get chamber state
        if chamber_index < len(self.test_manager.chamber_states):
            chamber_state = self.test_manager.chamber_states[chamber_index]
            
            # Re-initialize enhanced gauge with chamber state values
            self.initialize_enhanced_pressure_gauge(
                chamber_index,
                target=chamber_state.pressure_target,
                threshold=chamber_state.pressure_threshold,
                tolerance=chamber_state.pressure_tolerance,
                enabled=chamber_state.enabled
            )
            
            # Update pressure value if enabled
            if chamber_state.enabled and hasattr(chamber_state, 'current_pressure'):
                self.update_gauge_display(chamber_index, chamber_state.current_pressure)
    
    def _start_ui_updates(self):
        """Start regular UI updates for pressure gauges."""
        self.update_pressure_gauges()
        
    def update_pressure_gauges(self):
        """Update pressure displays with current readings."""
        try:
            # Update each chamber's pressure display
            for i in range(3):
                if i < len(self.test_manager.chamber_states):
                    chamber_state = self.test_manager.chamber_states[i]
                    if hasattr(chamber_state, 'enabled') and chamber_state.enabled:
                        if hasattr(chamber_state, 'current_pressure'):
                            self.update_gauge_display(i, chamber_state.current_pressure)
        except Exception as e:
            self.logger.error(f"Error updating pressure gauges: {e}")
        
        # Schedule next update (100ms interval is good for responsive gauges)
        self.parent.after(100, self.update_pressure_gauges)
    
    def _rebuild_reference_section(self):
        """Recreate the reference section based on current test mode."""
        if not hasattr(self, 'ref_frame'):
            self.logger.debug("No reference frame to rebuild")
            return
            
        # Get the current mode
        test_mode = self.settings_manager.get_setting('test_mode', "reference")
        self.logger.info(f"Rebuilding reference section for mode: {test_mode}")
        
        # Store any current reference
        current_ref = self.current_reference.get() if hasattr(self, 'current_reference') else ""
        
        # Remember the position of ref_frame in parent's children list
        parent = self.ref_frame.master
        children = parent.winfo_children()
        ref_index = children.index(self.ref_frame)
        
        # Find the widgets before and after ref_frame
        before_widget = children[ref_index - 1] if ref_index > 0 else None
        after_widget = children[ref_index + 1] if ref_index < len(children) - 1 else None
        
        # Destroy existing frame
        self.ref_frame.destroy()
        
        # Create new frame
        self.ref_frame = ttk.Frame(self.main_frame, style='Card.TFrame')
        
        # Pack it in the correct position
        if before_widget:
            self.ref_frame.pack(after=before_widget, fill=tk.X, pady=(0, 10))
        elif after_widget:
            self.ref_frame.pack(before=after_widget, fill=tk.X, pady=(0, 10))
        else:
            self.ref_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Title
        ttk.Label(
            self.ref_frame,
            text="Test Reference",
            style='CardTitle.TLabel'
        ).pack(anchor=tk.W, padx=15, pady=(10, 0))
        
        # Description text about the current mode
        description_frame = ttk.Frame(self.ref_frame, padding=(15, 10))
        description_frame.pack(fill=tk.X)
        
        description_text = "Scan a barcode to load test parameters." if test_mode == "reference" else "Using chamber parameters from settings."
        
        ttk.Label(
            description_frame,
            text=description_text,
            style='CardText.TLabel'
        ).pack(anchor=tk.W, pady=(5, 0))
        
        # Reference barcode section (only shown in reference mode)
        if test_mode == "reference":
            self.barcode_frame = ttk.Frame(self.ref_frame, padding=(15, 5, 15, 10))
            self.barcode_frame.pack(fill=tk.X)
            
            self.ref_label = ttk.Label(
                self.barcode_frame,
                text="Scan Reference Barcode:",
                style='CardText.TLabel'
            )
            self.ref_label.pack(side=tk.LEFT, padx=(0, 10))
            
            self.barcode_entry = ttk.Entry(
                self.barcode_frame,
                textvariable=self.barcode_var if hasattr(self, 'barcode_var') else None,
                width=30,
                font=UI_FONTS['VALUE'] if 'UI_FONTS' in globals() else ('Helvetica', 12)
            )
            self.barcode_entry.pack(side=tk.LEFT, padx=(0, 10), fill=tk.X, expand=True)
            
            # Bind Return key to handle barcode scan
            if hasattr(self, 'handle_barcode_scan'):
                self.barcode_entry.bind('<Return>', self.handle_barcode_scan)
            
            # Set focus to barcode entry for immediate scanning
            self.barcode_entry.focus_set()
        
        # Current reference display (initially hidden)
        self.ref_display_frame = ttk.Frame(self.ref_frame, padding=(15, 5, 15, 10))
        
        ttk.Label(
            self.ref_display_frame,
            text="Current Reference:",
            style='CardText.TLabel'
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        # Restore current reference or create new variable
        if not hasattr(self, 'current_reference'):
            self.current_reference = tk.StringVar(value=current_ref)
        
        self.ref_value_label = ttk.Label(
            self.ref_display_frame,
            textvariable=self.current_reference,
            style='Value.TLabel'
        )
        self.ref_value_label.pack(side=tk.LEFT, padx=(0, 10))
        
        # Show current reference if available
        if self.current_reference.get():
            self.ref_display_frame.pack(fill=tk.X)
        
        self.logger.info("Reference section rebuilt")
    
    def on_setting_changed(self, setting_name: str, new_value):
        """Handle settings changes that affect the main tab."""
        # Handle test mode changes
        if setting_name == 'test_mode':
            self._rebuild_reference_section()
            self.update_all()
    
    def on_tab_selected(self):
        """Called when tab is selected."""
        # Update all displays
        self.update_all()
        
    def on_tab_deselected(self):
        """Called when tab is about to be hidden."""
        # Check if we can safely leave the tab (e.g. no test running)
        if self.test_running:
            # Return False to prevent tab change
            return False
        
        # Allow tab change
        return True
    
    def cleanup(self):
        """Perform cleanup when tab is destroyed."""
        # Stop any scheduled UI updates
        try:
            # Cancel the after callbacks if possible
            if hasattr(self, 'parent') and self.parent:
                self.parent.after_cancel(self.update_pressure_gauges)
        except:
            pass