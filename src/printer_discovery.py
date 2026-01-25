"""
Modulo de descubrimiento automatico de impresoras
Detecta impresoras USB, puertos seriales y verifica impresoras de red
"""

import socket
import sys
from dataclasses import dataclass
from typing import Optional


@dataclass
class UsbPrinter:
    """Informacion de una impresora USB detectada"""
    vendor_id: int
    product_id: int
    manufacturer: Optional[str] = None
    product: Optional[str] = None
    serial_number: Optional[str] = None

    @property
    def vendor_id_hex(self) -> str:
        return f"0x{self.vendor_id:04x}"

    @property
    def product_id_hex(self) -> str:
        return f"0x{self.product_id:04x}"

    @property
    def display_name(self) -> str:
        if self.product:
            return f"{self.product} ({self.vendor_id_hex}:{self.product_id_hex})"
        if self.manufacturer:
            return f"{self.manufacturer} ({self.vendor_id_hex}:{self.product_id_hex})"
        return f"USB Device ({self.vendor_id_hex}:{self.product_id_hex})"


@dataclass
class SerialPort:
    """Informacion de un puerto serial"""
    device: str
    description: Optional[str] = None
    hwid: Optional[str] = None

    @property
    def display_name(self) -> str:
        if self.description and self.description != "n/a":
            return f"{self.device} - {self.description}"
        return self.device


# Vendor IDs conocidos de impresoras termicas/POS
KNOWN_PRINTER_VENDORS = {
    0x04b8: "Epson",
    0x0519: "Star Micronics",
    0x0dd4: "Bixolon",
    0x0fe6: "Xprinter",
    0x6868: "Generic POS",
    0x0483: "STMicroelectronics (Generic POS)",
    0x0456: "Analog Devices (Generic POS)",
    0x20d1: "Digi",
    0x1504: "Custom",
    0x0416: "Winbond",
    0x067b: "Prolific (USB-Serial)",
    0x10c4: "Silicon Labs (USB-Serial)",
    0x0403: "FTDI (USB-Serial)",
    0x1203: "TSC",
}

# Device classes de impresoras
PRINTER_DEVICE_CLASSES = {7}  # 7 = Printer class


def discover_usb_printers() -> list[UsbPrinter]:
    """
    Detecta impresoras USB conectadas.
    Retorna lista de impresoras encontradas.
    """
    printers = []

    try:
        import usb.core
        import usb.util
    except ImportError:
        # pyusb no instalado, retornar lista vacia
        return printers

    # Buscar dispositivos USB
    devices = usb.core.find(find_all=True)

    if devices is None:
        return printers

    for device in devices:
        try:
            vendor_id = device.idVendor
            product_id = device.idProduct

            # Verificar si es un vendor conocido de impresoras
            is_known_vendor = vendor_id in KNOWN_PRINTER_VENDORS

            # Verificar si es device class de impresora
            is_printer_class = device.bDeviceClass in PRINTER_DEVICE_CLASSES

            # Verificar interfaces
            has_printer_interface = False
            try:
                for cfg in device:
                    for intf in cfg:
                        if intf.bInterfaceClass in PRINTER_DEVICE_CLASSES:
                            has_printer_interface = True
                            break
            except Exception:
                pass

            # Si es vendor conocido o tiene clase de impresora, incluirlo
            if is_known_vendor or is_printer_class or has_printer_interface:
                # Intentar obtener strings descriptivos
                manufacturer = None
                product = None
                serial = None

                try:
                    manufacturer = usb.util.get_string(device, device.iManufacturer) if device.iManufacturer else None
                except Exception:
                    if is_known_vendor:
                        manufacturer = KNOWN_PRINTER_VENDORS.get(vendor_id)

                try:
                    product = usb.util.get_string(device, device.iProduct) if device.iProduct else None
                except Exception:
                    pass

                try:
                    serial = usb.util.get_string(device, device.iSerialNumber) if device.iSerialNumber else None
                except Exception:
                    pass

                printers.append(UsbPrinter(
                    vendor_id=vendor_id,
                    product_id=product_id,
                    manufacturer=manufacturer,
                    product=product,
                    serial_number=serial
                ))

        except Exception:
            # Ignorar dispositivos que no podemos leer
            continue

    return printers


def discover_usb_printers_fallback() -> list[UsbPrinter]:
    """
    Metodo alternativo para detectar impresoras USB usando lsusb en Linux.
    Usado cuando pyusb no esta disponible o falla.
    """
    import subprocess
    import re

    printers = []

    if sys.platform != "linux":
        return printers

    try:
        result = subprocess.run(
            ["lsusb"],
            capture_output=True,
            text=True,
            timeout=5
        )

        if result.returncode != 0:
            return printers

        # Parsear output de lsusb
        # Formato: Bus XXX Device XXX: ID XXXX:XXXX Manufacturer Product
        pattern = r"ID ([0-9a-fA-F]{4}):([0-9a-fA-F]{4})\s*(.*)"

        for line in result.stdout.splitlines():
            match = re.search(pattern, line)
            if match:
                vendor_id = int(match.group(1), 16)
                product_id = int(match.group(2), 16)
                description = match.group(3).strip()

                # Filtrar por vendors conocidos
                if vendor_id in KNOWN_PRINTER_VENDORS:
                    printers.append(UsbPrinter(
                        vendor_id=vendor_id,
                        product_id=product_id,
                        manufacturer=KNOWN_PRINTER_VENDORS.get(vendor_id),
                        product=description if description else None
                    ))

    except Exception:
        pass

    return printers


def discover_serial_ports() -> list[SerialPort]:
    """
    Lista puertos seriales disponibles (COM en Windows, ttyUSB/ttyACM en Linux).
    """
    ports = []

    try:
        from serial.tools import list_ports
    except ImportError:
        return ports

    for port in list_ports.comports():
        ports.append(SerialPort(
            device=port.device,
            description=port.description,
            hwid=port.hwid
        ))

    return ports


def test_network_printer(host: str, port: int = 9100, timeout: float = 3.0) -> bool:
    """
    Prueba conectividad a una impresora de red.
    Retorna True si la conexion fue exitosa.
    """
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception:
        return False


def test_serial_port(port: str, baudrate: int = 9600, timeout: float = 2.0) -> bool:
    """
    Prueba si un puerto serial esta disponible.
    """
    try:
        import serial
        ser = serial.Serial(port, baudrate, timeout=timeout)
        ser.close()
        return True
    except Exception:
        return False


def test_usb_printer(vendor_id: int, product_id: int) -> bool:
    """
    Prueba si una impresora USB esta accesible.
    """
    try:
        import usb.core
        device = usb.core.find(idVendor=vendor_id, idProduct=product_id)
        return device is not None
    except Exception:
        return False


def discover_all() -> dict:
    """
    Descubre todos los dispositivos de impresion disponibles.
    Retorna un diccionario con las impresoras encontradas.
    """
    # Intentar primero con pyusb, luego fallback
    usb_printers = discover_usb_printers()
    if not usb_printers and sys.platform == "linux":
        usb_printers = discover_usb_printers_fallback()

    serial_ports = discover_serial_ports()

    return {
        "usb": [
            {
                "vendor_id": p.vendor_id,
                "product_id": p.product_id,
                "vendor_id_hex": p.vendor_id_hex,
                "product_id_hex": p.product_id_hex,
                "manufacturer": p.manufacturer,
                "product": p.product,
                "serial_number": p.serial_number,
                "display_name": p.display_name
            }
            for p in usb_printers
        ],
        "serial": [
            {
                "device": p.device,
                "description": p.description,
                "hwid": p.hwid,
                "display_name": p.display_name
            }
            for p in serial_ports
        ]
    }


if __name__ == "__main__":
    # Test de descubrimiento
    print("Buscando dispositivos de impresion...\n")

    result = discover_all()

    print("=== Impresoras USB ===")
    if result["usb"]:
        for p in result["usb"]:
            print(f"  - {p['display_name']}")
    else:
        print("  No se encontraron impresoras USB")

    print("\n=== Puertos Seriales ===")
    if result["serial"]:
        for p in result["serial"]:
            print(f"  - {p['display_name']}")
    else:
        print("  No se encontraron puertos seriales")
