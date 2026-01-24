import subprocess
import re
import sys
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

class MSIMonitor:
    """
    Controls MSI MPG 321URX Monitor via DDC/CI using ddcutil.
    """
    VCP_INPUT_SOURCE = 0x60
    
    # Common Input Source Values (Hex)
    # 0x0f: DisplayPort 1
    # 0x10: DisplayPort 2
    # 0x11: HDMI 1
    # 0x12: HDMI 2
    # 0x1b: USB-C
    
    def __init__(self, bus: int = None):
        """
        Initialize the monitor controller.
        
        Args:
            bus (int, optional): I2C bus number. If None, auto-detects.
        """
        self.bus = bus
        if self.bus is None:
            self.detect_bus()

    def _run_command(self, cmd: list) -> str:
        """Runs a ddcutil command and returns output."""
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, check=True
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            logger.error(f"Command failed: {' '.join(cmd)}\nError: {e.stderr}")
            raise RuntimeError(f"ddcutil command failed: {e.stderr}")

    def detect_bus(self):
        """
        Detects the I2C bus for the MSI monitor.
        Look for 'MSI' or 'MPG' in ddcutil detect output.
        """
        logger.info("Detecting monitor bus...")
        try:
            # We use 'ddcutil detect' to scan for monitors
            result = subprocess.run(['ddcutil', 'detect'], capture_output=True, text=True)
            output = result.stdout
            
            # Simple parsing logic to find the bus associated with MSI
            # Output structure is like:
            # Display 1
            #    I2C bus:  /dev/i2c-15
            #    ...
            #    Mfg id:   MSI
            
            current_bus = None
            is_msi = False
            
            for line in output.splitlines():
                if "I2C bus:" in line:
                    match = re.search(r'/dev/i2c-(\d+)', line)
                    if match:
                        current_bus = int(match.group(1))
                        is_msi = False # Reset for new display block
                
                if "Mfg id:" in line and ("MSI" in line or "Microstep" in line):
                    is_msi = True
                
                # If we found an MSI monitor and have a bus, use it
                if is_msi and current_bus is not None:
                     # Verify it's not a false positive by checking model if needed, 
                     # but Mfg id usually suffices for this specific user case.
                     logger.info(f"Found MSI monitor on bus {current_bus}")
                     self.bus = current_bus
                     return

            if self.bus is None:
                raise RuntimeError("Could not detect MSI monitor. Is it connected via USB/DisplayPort?")
                
        except FileNotFoundError:
             raise RuntimeError("ddcutil not found. Please install it.")

    def get_input_source(self) -> int:
        """
        Gets the current input source VCP value.
        """
        if self.bus is None:
            raise RuntimeError("Bus not initialized")
            
        cmd = ['ddcutil', 'getvcp', str(self.VCP_INPUT_SOURCE), '--bus', str(self.bus), '--terse']
        # Output format for --terse: "VCP 60 C 10 10" (Command, Max, Current) or similar
        # ddcutil 2.x terse format: "0x60 0x0012" (feature, value) depending on version
        # Let's try standard output parsing which is more robust across versions unless we need speed.
        # Actually, let's stick to standard output for robustness as seen in 'ddcutil getvcp 60'
        # Output: VCP code 0x60 (Input Source                  ): DisplayPort-2 (sl=0x10)
        
        cmd = ['ddcutil', 'getvcp', f"0x{self.VCP_INPUT_SOURCE:02x}", '--bus', str(self.bus)]
        output = self._run_command(cmd)
        
        # Regex to extract sl=0x10 part
        match = re.search(r'sl=0x([0-9a-fA-F]+)', output)
        if match:
            return int(match.group(1), 16)
        
        raise RuntimeError(f"Could not parse VCP value from: {output}")

    def set_input_source(self, source_hex: int):
        """
        Sets the input source to the given hex value.
        """
        if self.bus is None:
            raise RuntimeError("Bus not initialized")
        
        logger.info(f"Setting input source to 0x{source_hex:02x} on bus {self.bus}...")
        cmd = ['ddcutil', 'setvcp', f"0x{self.VCP_INPUT_SOURCE:02x}", f"0x{source_hex:02x}", '--bus', str(self.bus)]
        self._run_command(cmd)
        logger.info("Input source set command sent.")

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
