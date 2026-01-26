import logging
import platform
import subprocess
import re

try:
    from monitorcontrol import get_monitors
except ImportError:
    get_monitors = None

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

class MSIMonitor:
    """
    Controls MSI MPG 321URX Monitor via DDC/CI.
    Uses monitorcontrol (preferred) or ddcutil (fallback on Linux).
    """
    VCP_INPUT_SOURCE = 0x60
    
    def __init__(self):
        """
        Initialize the monitor controller.
        """
        self.monitor = None
        self.bus = None # For ddcutil fallback
        self.detect_monitor()

    def detect_monitor(self):
        """
        Detects the MSI monitor using monitorcontrol or ddcutil.
        """
        # 1. Try monitorcontrol (Cross-platform)
        if get_monitors:
            logger.info("Attempting to detect monitor via monitorcontrol...")
            try:
                monitors = get_monitors()
                found_monitors = []
                for monitor in monitors:
                    found_monitors.append(monitor)
                    try:
                        with monitor:
                            caps = monitor.get_vcp_capabilities()
                            model = caps.get('model', '').upper()
                            mfg = caps.get('mfg', '').upper()
                            # Also check monitor name if capabilities are sparse
                            name = getattr(monitor, 'name', '').upper()
                            
                            logger.info(f"Checking monitor: {mfg} | {model} | {name}")
                            
                            keywords = ["MSI", "MICROSTEP", "MAG", "MPG", "321URX"]
                            if any(k in model or k in mfg or k in name for k in keywords):
                                logger.info(f"Matched MSI monitor: {model or name}")
                                self.monitor = monitor
                                return
                    except Exception as e:
                        logger.debug(f"Failed to get capabilities for a monitor: {e}")

                # Fallback: if we found any monitor but couldn't match MSI by name, 
                # just pick the first one as many MSI monitors don't report mfg/model correctly via DDC.
                if found_monitors:
                    logger.warning("No explicit MSI monitor found via capabilities. Using first detected monitor as fallback.")
                    self.monitor = found_monitors[0]
                    return
            except Exception as e:
                logger.error(f"monitorcontrol detection process failed: {e}")

        # 2. Try ddcutil fallback (Linux only)
        if platform.system() == "Linux":
            logger.info("Attempting to detect monitor via ddcutil fallback...")
            try:
                result = subprocess.run(['ddcutil', 'detect'], capture_output=True, text=True)
                output = result.stdout
                current_bus = None
                is_msi = False
                for line in output.splitlines():
                    if "I2C bus:" in line:
                        match = re.search(r'/dev/i2c-(\d+)', line)
                        if match:
                            current_bus = int(match.group(1))
                            is_msi = False
                    if "Mfg id:" in line and ("MSI" in line or "Microstep" in line):
                        is_msi = True
                    if is_msi and current_bus is not None:
                         logger.info(f"Found MSI monitor via ddcutil on bus {current_bus}")
                         self.bus = current_bus
                         return
            except Exception as e:
                logger.error(f"ddcutil detection failed: {e}")

        if not self.monitor and self.bus is None:
             raise RuntimeError("Could not detect any DDC/CI compatible monitor.")

    def get_input_source(self) -> int:
        """
        Gets the current input source VCP value.
        """
        if self.monitor:
            with self.monitor:
                # Returns an InputSource enum or int depending on version
                res = self.monitor.get_input_source()
                if hasattr(res, 'value'):
                    return res.value
                return int(res)
        
        if self.bus is not None:
             cmd = ['ddcutil', 'getvcp', f"0x{self.VCP_INPUT_SOURCE:02x}", '--bus', str(self.bus)]
             result = subprocess.run(cmd, capture_output=True, text=True, check=True)
             output = result.stdout
             match = re.search(r'sl=0x([0-9a-fA-F]+)', output)
             if match:
                 return int(match.group(1), 16)
             raise RuntimeError(f"Could not parse VCP value from: {output}")

        raise RuntimeError("Monitor not initialized")

    def set_input_source(self, source_hex: int):
        """
        Sets the input source to the given hex value.
        """
        if self.monitor:
            logger.info(f"Setting input source to 0x{source_hex:02x} via monitorcontrol...")
            with self.monitor:
                # monitorcontrol handles int values for input source
                self.monitor.set_input_source(source_hex)
            return

        if self.bus is not None:
            logger.info(f"Setting input source to 0x{source_hex:02x} via ddcutil on bus {self.bus}...")
            cmd = ['ddcutil', 'setvcp', f"0x{self.VCP_INPUT_SOURCE:02x}", f"0x{source_hex:02x}", '--bus', str(self.bus)]
            subprocess.run(cmd, capture_output=True, text=True, check=True)
            return

        raise RuntimeError("Monitor not initialized")

    def get_friendly_name(self, hex_code: int) -> str:
        """Returns a human-readable name for known input codes."""
        mapping = {
            0x0f: "DisplayPort 1",
            0x10: "DisplayPort 2",
            0x11: "HDMI 1",
            0x12: "HDMI 2",
            0x1b: "USB-C" 
        }
        return mapping.get(hex_code, f"Unknown (0x{hex_code:02x})")
