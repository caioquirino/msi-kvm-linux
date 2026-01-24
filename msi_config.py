import json
import os
import shutil
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "msi-kvm"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_INPUTS = {
    "0x0f": {"name": "DisplayPort 1", "visible": True, "shortcut": ""},
    "0x10": {"name": "USB-C (DP Alt)", "visible": True, "shortcut": ""},
    "0x11": {"name": "HDMI 1", "visible": True, "shortcut": ""},
    "0x12": {"name": "HDMI 2", "visible": True, "shortcut": ""},
    # 0x1b is often standard USB-C, but on this monitor USB-C appears as 0x10 (DP Alt Mode)
    # We keep it but hide it by default to avoid confusion, or user can enable it if needed.
    "0x1b": {"name": "Legacy USB-C", "visible": False, "shortcut": ""}
}

class ConfigManager:
    def __init__(self):
        self.config = self._load_config()

    def _load_config(self):
        if not CONFIG_FILE.exists():
            return self._create_default_config()
        
        try:
            with open(CONFIG_FILE, 'r') as f:
                data = json.load(f)
                # Merge with defaults to ensure all keys exist (basic migration)
                # Note: This is a simple merge, doesn't handle deleted keys from default
                merged = {"inputs": DEFAULT_INPUTS.copy()}
                if "inputs" in data:
                    for k, v in data["inputs"].items():
                        if k in merged["inputs"]:
                            merged["inputs"][k].update(v)
                return merged
        except json.JSONDecodeError:
            return self._create_default_config()

    def _create_default_config(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        config = {"inputs": DEFAULT_INPUTS}
        self.save_config(config)
        return config

    def save_config(self, new_config=None):
        if new_config:
            self.config = new_config
        
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_FILE, 'w') as f:
            json.dump(self.config, f, indent=4)

    def get_inputs(self):
        return self.config.get("inputs", DEFAULT_INPUTS)

    def get_visible_inputs(self):
        return {k: v for k, v in self.get_inputs().items() if v.get("visible", True)}

    def get_input_name(self, hex_code):
        key = f"0x{hex_code:02x}"
        inputs = self.get_inputs()
        if key in inputs:
            return inputs[key]["name"]
        return f"Unknown (0x{hex_code:02x})"

if __name__ == "__main__":
    # Test
    cm = ConfigManager()
    print(json.dumps(cm.config, indent=2))
