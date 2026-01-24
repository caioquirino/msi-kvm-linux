from setuptools import setup

setup(
    name="msi-kvm",
    version="1.1.0",
    description="Control input switching for MSI MPG 321URX QD-OLED monitors via DDC/CI",
    author="Caio Quirino",
    author_email="your.email@example.com",
    py_modules=["msi_monitor", "msi_kvm", "msi_gui", "msi_config"],
    install_requires=[
        # "PyGObject", # Normally installed via system package manager
    ],
    entry_points={
        "console_scripts": [
            "msi-kvm=msi_kvm:main",
        ],
        "gui_scripts": [
            "msi-kvm-gui=msi_gui:main",
        ],
    },
    data_files=[
        ('share/applications', ['com.caioquirino.msikvm.desktop']),
    ],
)
