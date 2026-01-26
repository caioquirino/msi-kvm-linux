import sys
import threading
import pystray
from PIL import Image, ImageDraw
import tkinter as tk
from tkinter import ttk, messagebox
import os
import time

from msi_monitor import MSIMonitor, logger
from msi_config import ConfigManager

class MSIWindowsGUI:
    def __init__(self):
        self.config_manager = ConfigManager()
        self.monitor = None
        self.icon = None
        self.active_input = None
        self.settings_window = None
        
        # Tkinter root (hidden)
        self.root = tk.Tk()
        self.root.withdraw()
        
        self.init_monitor()
        
        # Start background polling
        self.polling_thread = threading.Thread(target=self._status_polling, daemon=True)
        self.polling_thread.start()

    def init_monitor(self):
        try:
            self.monitor = MSIMonitor()
        except Exception as e:
            logger.error(f"Monitor init failed: {e}")

    def _status_polling(self):
        """Poll monitor status every 10 seconds in the background."""
        while True:
            if self.monitor:
                try:
                    new_input = self.monitor.get_input_source()
                    if new_input != self.active_input:
                        self.active_input = new_input
                        self.on_refresh()
                except Exception as e:
                    logger.debug(f"Polling failed: {e}")
            time.sleep(10)

    def create_menu(self):
        inputs = self.config_manager.get_visible_inputs()
        sorted_keys = sorted(inputs.keys(), key=lambda x: int(x, 16))
        
        menu_items = []
        
        for hex_code in sorted_keys:
            data = inputs[hex_code]
            code_int = int(hex_code, 16)
            label = data['name']
            if self.active_input == code_int:
                label = f"✓ {label}"
                
            menu_items.append(pystray.MenuItem(label, self.on_switch_input(code_int)))
            
        menu_items.append(pystray.Menu.SEPARATOR)
        menu_items.append(pystray.MenuItem("Settings", self.on_open_settings))
        menu_items.append(pystray.MenuItem("Refresh Status", self.on_refresh_manual))
        menu_items.append(pystray.Menu.SEPARATOR)
        menu_items.append(pystray.MenuItem("Quit", self.on_quit))
        
        return pystray.Menu(*menu_items)

    def on_switch_input(self, hex_code):
        def wrapper():
            if self.monitor:
                threading.Thread(target=self._switch_thread, args=(hex_code,), daemon=True).start()
        return wrapper

    def _switch_thread(self, hex_code):
        try:
            self.monitor.set_input_source(hex_code)
            # Fetch status immediately after switch
            self.active_input = self.monitor.get_input_source()
            self.on_refresh()
        except Exception as e:
            logger.error(f"Switch failed: {e}")

    def on_refresh_manual(self, icon=None, item=None):
        def task():
            if self.monitor:
                try:
                    self.active_input = self.monitor.get_input_source()
                    self.on_refresh()
                except Exception as e:
                    logger.error(f"Manual refresh failed: {e}")
        threading.Thread(target=task, daemon=True).start()

    def on_open_settings(self, icon=None, item=None):
        logger.info("Settings menu item clicked")
        # Ensure the main thread handles the window showing
        self.root.after(0, self._show_settings)

    def _show_settings(self):
        logger.info("Inside _show_settings")
        try:
            if not self.settings_window or not self.settings_window.winfo_exists():
                logger.info("Creating new settings window")
                self.settings_window = tk.Toplevel(self.root)
                self.settings_window.title("MSI KVM Settings")
                self.settings_window.geometry("400x550")
                self.settings_window.resizable(False, False)
                
                # We don't use transient(self.root) here because root is withdrawn
                # which can sometimes lead to the child being hidden too.
                
                frame = ttk.Frame(self.settings_window, padding="20")
                frame.pack(fill=tk.BOTH, expand=True)

                tk.Label(frame, text="Active Inputs", font=("Segoe UI", 12, "bold")).pack(anchor=tk.W, pady=(0, 5))
                tk.Label(frame, text="Choose which inputs to show in the tray menu.", font=("Segoe UI", 9), wraplength=350, fg="#666").pack(anchor=tk.W, pady=(0, 20))

                inputs = self.config_manager.get_inputs()
                sorted_keys = sorted(inputs.keys(), key=lambda x: int(x, 16))
                
                vars_map = {}

                for hex_code in sorted_keys:
                    data = inputs[hex_code]
                    f = ttk.Frame(frame)
                    f.pack(fill=tk.X, pady=5)
                    
                    var = tk.BooleanVar(value=data.get("visible", True))
                    ttk.Checkbutton(f, variable=var).pack(side=tk.LEFT)
                    
                    entry = ttk.Entry(f, font=("Segoe UI", 9))
                    entry.insert(0, data.get("name", f"Input {hex_code}"))
                    entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10)
                    
                    vars_map[hex_code] = (var, entry)

                def save():
                    logger.info("Saving settings")
                    cfg = self.config_manager.config
                    for hex_code, (var, entry) in vars_map.items():
                        cfg["inputs"][hex_code]["visible"] = var.get()
                        cfg["inputs"][hex_code]["name"] = entry.get()
                    self.config_manager.save_config(cfg)
                    self.on_refresh()
                    self.settings_window.withdraw() # Just hide it

                button_frame = ttk.Frame(frame)
                button_frame.pack(fill=tk.X, pady=(30, 0))
                
                ttk.Button(button_frame, text="Save Settings", command=save).pack(side=tk.RIGHT)
                ttk.Button(button_frame, text="Cancel", command=self.settings_window.withdraw).pack(side=tk.RIGHT, padx=10)

                # Handle close button by hiding instead of destroying
                self.settings_window.protocol("WM_DELETE_WINDOW", self.settings_window.withdraw)
            
            # Show and bring to front
            self.settings_window.deiconify()
            self.settings_window.lift()
            self.settings_window.focus_force()
            self.settings_window.update() # Force update to make sure it draws immediately
            logger.info("Settings window should now be visible")
            
        except Exception as e:
            logger.error(f"Failed to show settings: {e}")
            
        except Exception as e:
            logger.error(f"Failed to show settings: {e}")

    def on_refresh(self, icon=None, item=None):
        if self.icon:
            self.icon.menu = self.create_menu()

    def on_quit(self, icon, item):
        self.icon.stop()
        self.root.quit()

    def create_icon_image(self):
        # Create a more "premium" looking monitor icon
        size = 64
        image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        
        # Monitor Frame (Dark Grey)
        draw.rectangle([8, 12, 56, 44], fill="#333", outline="#555", width=2)
        # Screen (Gradient-like or just different color)
        draw.rectangle([12, 16, 52, 40], fill="#0078d7")
        # Stand
        draw.rectangle([28, 44, 36, 52], fill="#444")
        draw.rectangle([20, 52, 44, 56], fill="#444")
        
        return image

    def run(self):
        # Create the tray icon
        self.icon = pystray.Icon(
            "msi_kvm", 
            self.create_icon_image(), 
            "MSI KVM Control", 
            self.create_menu()
        )
        
        # Run pystray in a separate thread
        threading.Thread(target=self.icon.run, daemon=True).start()
        
        # Run Tkinter mainloop on the main thread
        self.root.mainloop()

if __name__ == "__main__":
    app = MSIWindowsGUI()
    app.run()
