# MSI MPG 321URX KVM Switcher (Linux)

A modern Linux tool to control the KVM input switching on MSI MPG 321URX QD-OLED monitors via DDC/CI. 

Features:
*   **System Tray App**: Quick access to switch inputs.
*   **Settings GUI**: Rename inputs, hide unused ones, and toggle Autostart.
*   **CLI**: Scriptable command line interface.
*   **Smart Toggling**: Cycles only through your "Visible" inputs.
*   **Active Indicator**: Shows which input is currently active.

## Installation

### Arch Linux / Manjaro
Clone the repository and install with `makepkg`:

```bash
git clone https://github.com/caioquirino/msi-kvm-linux.git
cd msi-kvm-linux
makepkg -si
```

## Usage

### GUI
Run `msi-kvm-gui` or launch "MSI KVM GUI" from your application menu.
*   **Right-click tray icon**: Quick switch, settings, refresh.
*   **Settings**: Configure input names, visibility, and "Start on Boot".

### CLI
```bash
# Toggle to the next visible input
msi-kvm toggle

# Show current status
msi-kvm status

# Set specific input (by hex code or alias)
msi-kvm set --input usbc
msi-kvm set --value 0x0f
```

## Keyboard Shortcuts (KDE Plasma)

To bind a key (e.g., `Ctrl+Alt+Shift+Right`) to switch inputs:

1.  Open **System Settings** -> **Shortcuts** -> **Custom Shortcuts**.
2.  Right-click in the list -> **New** -> **Global Shortcut** -> **Command/URL**.
3.  Name it "MSI KVM Toggle".
4.  **Trigger** tab: Press your desired key combination (e.g., `Ctrl+Alt+Shift+Right`).
5.  **Action** tab: Enter the command:
    ```bash
    msi-kvm toggle
    ```
6.  Click **Apply**.

### Switch to Specific Input via Shortcut
If you want separate keys for PC vs Mac:
*   Command for PC: `msi-kvm set --value 0x0f` (DisplayPort 1)
*   Command for Linux: `msi-kvm set --value 0x10` (USB-C / DP2)
