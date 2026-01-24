#!/usr/bin/env python3
import sys
import threading
import signal
import gi
import shutil
import subprocess
import os

gi.require_version('Gtk', '3.0')
gi.require_version('Handy', '1')
# For Tray Icon support
try:
    gi.require_version('AyatanaAppIndicator3', '0.1')
    from gi.repository import AyatanaAppIndicator3 as AppIndicator
except ValueError:
    print("AyatanaAppIndicator3 not found. Tray icon might not appear.")
    AppIndicator = None

from gi.repository import Gtk, Handy as Hdy, GLib, Gio

from msi_monitor import MSIMonitor, logger
from msi_config import ConfigManager

# Application ID
APP_ID = 'com.caioquirino.msikvm'

class MSIGUIApp(Gtk.Application):
    def __init__(self, **kwargs):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.FLAGS_NONE, **kwargs)
        self.config_manager = ConfigManager()
        self.monitor = None
        self.indicator = None
        self.active_input = None
        
        # Connect to system signals to handle Ctrl+C nicely
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, self.quit)

    def do_startup(self):
        Gtk.Application.do_startup(self)
        Hdy.init() # Initialize LibHandy

    def do_activate(self):
        self.init_tray()
        self.refresh_status() # Check status on startup
        
        # Poll status every 5 seconds to detect external changes
        GLib.timeout_add_seconds(5, self.refresh_status_bool)
        
        # Keep the application running even if no window is visible
        self.hold()
        print("MSI KVM GUI started. Look for the 'video-display' icon in your system tray.")

    def refresh_status_bool(self):
        """Wrapper for refresh_status that returns True to keep GLib timeout alive."""
        self.refresh_status()
        return True

    def init_monitor(self):
        try:
             self.monitor = MSIMonitor()
        except Exception as e:
             # Don't spam notifications on init
             print(f"Monitor init failed: {e}")

    def refresh_status(self):
        threading.Thread(target=self._status_thread).start()

    def _status_thread(self):
        if not self.monitor:
            self.init_monitor()
        
        if self.monitor:
            try:
                code = self.monitor.get_input_source()
                # Schedule UI update on main thread
                GLib.idle_add(self.update_active_input, code)
            except Exception as e:
                print(f"Failed to get status: {e}")

    def update_active_input(self, hex_code):
        if self.active_input == hex_code:
            return # No change, avoid flickering
            
        self.active_input = hex_code
        self.update_menu()
        # Also update window if open? (Handled via signal/polling usually, simpler to just poll when window opens)
        
    def init_tray(self):
        if self.indicator:
            return 

        if not AppIndicator:
            self.notify("Error", "AppIndicator library missing. Install libayatana-appindicator.")
            return

        self.indicator = AppIndicator.Indicator.new(
            APP_ID,
            "video-display", # System icon name
            AppIndicator.IndicatorCategory.APPLICATION_STATUS
        )
        self.indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        
        self.update_menu()

    def update_menu(self):
        if not self.indicator:
            return

        menu = Gtk.Menu()
        
        # Visible Inputs
        inputs = self.config_manager.get_visible_inputs()
        
        # Sort inputs by hex code
        sorted_keys = sorted(inputs.keys(), key=lambda x: int(x, 16))

        for hex_code in sorted_keys:
            data = inputs[hex_code]
            code_int = int(hex_code, 16)
            
            label = data['name']
            if self.active_input == code_int:
                label = f"{label} (Active)"
                # Alternatively use RadioMenuItem if we want radio behavior in menu
                item = Gtk.RadioMenuItem(label=label)
                item.set_active(True)
            else:
                 item = Gtk.MenuItem(label=label)

            item.connect("activate", self.on_switch_input, code_int)
            menu.append(item)
        
        menu.append(Gtk.SeparatorMenuItem())
        
        settings_item = Gtk.MenuItem(label="Settings")
        settings_item.connect("activate", self.on_open_settings)
        menu.append(settings_item)
        
        refresh_item = Gtk.MenuItem(label="Refresh Status")
        refresh_item.connect("activate", lambda w: self.refresh_status())
        menu.append(refresh_item)
        
        menu.append(Gtk.SeparatorMenuItem())
        
        quit_item = Gtk.MenuItem(label="Quit")
        quit_item.connect("activate", lambda w: self.quit())
        menu.append(quit_item)
        
        menu.show_all()
        self.indicator.set_menu(menu)
    
    def on_switch_input(self, widget, hex_code):
        # Prevent triggering on radio deselect
        if isinstance(widget, Gtk.RadioMenuItem) and not widget.get_active():
            return

        if not self.monitor:
             self.init_monitor()
        
        if self.monitor:
            threading.Thread(target=self.switch_thread, args=(hex_code,)).start()
        else:
            self.notify("Error", "Monitor not detected.")

    def switch_thread(self, hex_code):
        try:
            name = self.config_manager.get_input_name(hex_code)
            self.monitor.set_input_source(hex_code)
            self.notify("KVM", f"Switched to {name}")
            # Update status after switch
            self.refresh_status()
        except Exception as e:
            self.notify("Error", f"Failed to switch: {e}")

    def on_open_settings(self, widget):
        # Refresh status before opening
        self.refresh_status()
        # Check if window already exists to avoid duplicates
        win = SettingsWindow(self)
        win.present()

    def notify(self, title, message):
         if shutil.which('notify-send'):
            subprocess.run(['notify-send', '-a', 'MSI KVM', '-i', 'video-display', title, message])


class SettingsWindow(Hdy.PreferencesWindow):
    def __init__(self, app):
        super().__init__(application=app, title="MSI KVM Settings")
        self.app = app
        self.config_manager = app.config_manager
        self.set_default_size(800, 800)
        
        page = Hdy.PreferencesPage()
        
        # General Settings (Autostart)
        gen_group = Hdy.PreferencesGroup(title="General")
        
        row_auto = Hdy.ActionRow(title="Start on Boot")
        row_auto.set_subtitle("Automatically start MSI KVM GUI when you log in")
        
        switch_auto = Gtk.Switch()
        switch_auto.set_active(self.check_autostart())
        switch_auto.set_valign(Gtk.Align.CENTER)
        switch_auto.connect("state-set", self.toggle_autostart)
        
        row_auto.add(switch_auto)
        gen_group.add(row_auto)
        page.add(gen_group)
        
        group = Hdy.PreferencesGroup(title="Active Inputs", description="Choose which inputs to show in the menu and toggle list.")
        
        inputs = self.config_manager.get_inputs()
        sorted_keys = sorted(inputs.keys(), key=lambda x: int(x, 16))
        
        self.rows = []

        for hex_code in sorted_keys:
            data = inputs[hex_code]
            code_int = int(hex_code, 16)
            
            title = f"Input {hex_code}"
            row = Hdy.ActionRow(title=title)
            
            # Add Active Indicator
            if self.app.active_input == code_int:
                row.set_subtitle("Currently Active")
                icon = Gtk.Image.new_from_icon_name("object-select-symbolic", Gtk.IconSize.DIALOG)
                row.add_prefix(icon)
            
            toggle = Gtk.Switch()
            toggle.set_active(data.get("visible", True))
            toggle.set_valign(Gtk.Align.CENTER)
            
            entry = Gtk.Entry()
            entry.set_text(data.get("name", ""))
            entry.set_valign(Gtk.Align.CENTER)
            entry.set_width_chars(20)
            
            toggle.connect("state-set", lambda w, state, e=entry: e.set_sensitive(state))
            entry.set_sensitive(toggle.get_active())

            row.add(entry)
            row.add(toggle)
            
            self.rows.append({
                "hex": hex_code,
                "toggle": toggle,
                "entry": entry
            })
            
            group.add(row)
        
        page.add(group)
        self.add(page)
        
        self.connect("delete-event", self.on_close)
        self.show_all()

    def check_autostart(self):
        autostart_file = GLib.get_user_config_dir() + "/autostart/com.caioquirino.msikvm.desktop"
        return Gio.File.new_for_path(autostart_file).query_exists()

    def toggle_autostart(self, switch, state):
        config_dir = GLib.get_user_config_dir()
        autostart_dir = config_dir + "/autostart"
        autostart_file = autostart_dir + "/com.caioquirino.msikvm.desktop"
        
        if state:
            try:
                if not os.path.exists(autostart_dir):
                    os.makedirs(autostart_dir)
                
                content = """[Desktop Entry]
Name=MSI KVM GUI
Comment=Control MSI Monitor Inputs
Exec=msi-kvm-gui
Icon=video-display
Type=Application
Categories=Utility;System;
Terminal=false
X-GNOME-Autostart-enabled=true
"""
                with open(autostart_file, 'w') as f:
                    f.write(content)
            except Exception as e:
                print(f"Failed to enable autostart: {e}")
                return True 
        else:
            try:
                if os.path.exists(autostart_file):
                    os.remove(autostart_file)
            except Exception as e:
                print(f"Failed to disable autostart: {e}")

    def on_close(self, *args):
        cfg = self.config_manager.config
        for row in self.rows:
            hex_code = row["hex"]
            is_visible = row["toggle"].get_active()
            name = row["entry"].get_text()
            
            cfg["inputs"][hex_code]["visible"] = is_visible
            cfg["inputs"][hex_code]["name"] = name
            
        self.config_manager.save_config(cfg)
        self.app.update_menu()
        return False # Propagate even (close window)

def main():
    app = MSIGUIApp()
    app.run(sys.argv)

if __name__ == '__main__':
    main()
