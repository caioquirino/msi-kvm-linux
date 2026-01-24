#!/usr/bin/env python3
import argparse
import sys
import shutil
import subprocess
from msi_monitor import MSIMonitor, logger
from msi_config import ConfigManager

def notify(title, message):
    """Sends a desktop notification if notify-send is available."""
    if shutil.which('notify-send'):
        subprocess.run(['notify-send', '-a', 'MSI KVM', '-i', 'video-display', title, message])

def main():
    parser = argparse.ArgumentParser(description="MSI MPG 321URX KVM Switcher Control")
    parser.add_argument('command', choices=['status', 'toggle', 'set'], help="Command to execute")
    parser.add_argument('--input', help="Input to set (e.g., usbc, dp1, dp2, hdmi1)", required=False)
    parser.add_argument('--value', type=str, help="Raw hex value to set (e.g., 0x1b)", required=False)
    
    args = parser.parse_args()
    
    config = ConfigManager() # Load user config

    try:
        monitor = MSIMonitor()
    except RuntimeError as e:
        print(f"Error: {e}")
        notify("MSI KVM Error", str(e))
        sys.exit(1)

    if args.command == 'status':
        try:
            current = monitor.get_input_source()
            name = config.get_input_name(current)
            print(f"Current Input: {name} (0x{current:02x})")
        except RuntimeError as e:
            print(f"Error getting status: {e}")
            sys.exit(1)

    elif args.command == 'toggle':
        # Smart toggle: Cycle through VISIBLE inputs only
        try:
            current = monitor.get_input_source()
            visible_inputs = config.get_visible_inputs()
            
            # Sort inputs by hex code to have a deterministic order
            sorted_codes = sorted([int(k, 16) for k in visible_inputs.keys()])
            
            if not sorted_codes:
                print("Error: No inputs set to visible in config!")
                sys.exit(1)
            
            # Find next input
            target = None
            if current in sorted_codes:
                idx = sorted_codes.index(current)
                target = sorted_codes[(idx + 1) % len(sorted_codes)]
            else:
                # If current unknown, jump to first visible
                target = sorted_codes[0]
            
            target_name = config.get_input_name(target)
            print(f"Switching from {config.get_input_name(current)} to {target_name}...")
            monitor.set_input_source(target)
            notify("MSI KVM", f"Switched to {target_name}")
            
        except RuntimeError as e:
            print(f"Error toggling: {e}")
            notify("MSI KVM Failed", str(e))
            sys.exit(1)

    elif args.command == 'set':
        target = None
        if args.value:
            target = int(args.value, 16)
        elif args.input:
            # Check config names first? Or static mapping?
            # Let's keep the static mapping for convenience, but maybe add config name search?
            mapping = {
                'dp1': 0x0f,
                'dp2': 0x10,
                'hdmi1': 0x11,
                'hdmi2': 0x12,
                'usbc': 0x1b
            }
            target = mapping.get(args.input.lower())
        
        if target is None:
            print("Error: Must specify --input or --value")
            sys.exit(1)
            
        try:
            monitor.set_input_source(target)
            print(f"Set input to 0x{target:02x}")
        except RuntimeError as e:
            print(f"Error setting input: {e}")
            sys.exit(1)

if __name__ == "__main__":
    main()
