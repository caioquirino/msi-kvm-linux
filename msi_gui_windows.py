import sys
import threading
import pystray
from PIL import Image
import tkinter as tk
from tkinter import ttk
import os

from msi_monitor import MSIMonitor, logger
from msi_config import ConfigManager

class MSIWindowsGUI:
    def __init__(self):
        self.config_manager = ConfigManager()
        self.monitor = None
        self.icon = None
        self.init_monitor()
        
    def init_monitor(self):
        try:
            self.monitor = MSIMonitor()
        except Exception as e:
            logger.error(f"Monitor init failed: {e}")

    def create_menu(self):
        inputs = self.config_manager.get_visible_inputs()
        sorted_keys = sorted(inputs.keys(), key=lambda x: int(x, 16))
        
        menu_items = []
        
        # Get active input for marking
        active_input = None
        if self.monitor:
            try:
                active_input = self.monitor.get_input_source()
            except:
                pass

        for hex_code in sorted_keys:
            data = inputs[hex_code]
            code_int = int(hex_code, 16)
            label = data['name']
            if active_input == code_int:
                label = f"✓ {label}"
                
            menu_items.append(pystray.MenuItem(label, self.on_switch_input(code_int)))
            
        menu_items.append(pystray.Menu.Separator())
        menu_items.append(pystray.MenuItem("Settings", self.on_open_settings))
        menu_items.append(pystray.MenuItem("Refresh", self.on_refresh))
        menu_items.append(pystray.Menu.Separator())
        menu_items.append(pystray.MenuItem("Quit", self.on_quit))
        
        return pystray.Menu(*menu_items)

    def on_switch_input(self, hex_code):
        def wrapper():
            if self.monitor:
                threading.Thread(target=self._switch_thread, args=(hex_code,)).start()
        return wrapper

    def _switch_thread(self, hex_code):
        try:
            self.monitor.set_input_source(hex_code)
            # We don't have a good cross-platform notification here without adding more libs, 
            # but usually the monitor switching is feedback enough.
            # Could use plyer.notification if needed.
            self.on_refresh()
        except Exception as e:
            logger.error(f"Switch failed: {e}")

    def on_open_settings(self, icon, item):
        # Open a simple Tkinter window for settings
        root = tk.Tk()
        root.title("MSI KVM Settings")
        root.geometry("400x500")
        
        # Simple list of inputs with checkboxes and names
        # ... implementation details ...
        label = tk.Label(root, text="Settings window (Placeholder)")
        label.pack(pady=20)
        
        root.mainloop()

    def on_refresh(self, icon=None, item=None):
        if self.icon:
            self.icon.menu = self.create_menu()

    def on_quit(self, icon, item):
        self.icon.stop()

    def run(self):
        # Build-in icon or load from file
        # Using a simple square for now as placeholder
        image = Image.new('RGB', (64, 64), color=(0, 120, 215)) # MSI Blue?
        
        self.icon = pystray.Icon("msi_kvm", image, "MSI KVM Control", self.create_menu())
        self.icon.run()

if __name__ == "__main__":
    app = MSIWindowsGUI()
    app.run()
