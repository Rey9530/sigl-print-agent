"""
Impresora ESC/POS para impresoras termicas
Soporta conexion USB, serial y red
"""

import logging
from typing import Optional

from .base_printer import BasePrinter

logger = logging.getLogger("EscPosPrinter")

# Importar python-escpos solo si esta disponible
try:
    from escpos.printer import Usb, Serial, Network
    from escpos.exceptions import USBNotFoundError

    ESCPOS_AVAILABLE = True
except ImportError:
    ESCPOS_AVAILABLE = False
    logger.warning("python-escpos no instalado. Instalar con: pip install python-escpos")


class EscPosPrinter(BasePrinter):
    """Impresora termica ESC/POS"""

    def __init__(
        self,
        connection_type: str = "usb",
        usb_config: dict = None,
        serial_config: dict = None,
        network_config: dict = None,
    ):
        super().__init__()
        self.connection_type = connection_type
        self.usb_config = usb_config or {}
        self.serial_config = serial_config or {}
        self.network_config = network_config or {}
        self.printer = None

        if not ESCPOS_AVAILABLE:
            raise RuntimeError(
                "python-escpos no esta instalado. "
                "Ejecute: pip install python-escpos"
            )

        # Conectar automaticamente
        self.connect()

    def connect(self):
        """Establece conexion con la impresora"""
        try:
            if self.connection_type == "usb":
                vendor_id = self.usb_config.get("vendor_id", 0x04B8)
                product_id = self.usb_config.get("product_id", 0x0202)

                # Convertir strings hex a int si es necesario
                if isinstance(vendor_id, str):
                    vendor_id = int(vendor_id, 16)
                if isinstance(product_id, str):
                    product_id = int(product_id, 16)

                logger.info(f"Conectando a USB vendor={hex(vendor_id)}, product={hex(product_id)}")
                self.printer = Usb(vendor_id, product_id)

            elif self.connection_type == "serial":
                port = self.serial_config.get("port", "/dev/ttyUSB0")
                baudrate = self.serial_config.get("baudrate", 9600)
                logger.info(f"Conectando a puerto serial {port} @ {baudrate}")
                self.printer = Serial(devfile=port, baudrate=baudrate)

            elif self.connection_type == "network":
                host = self.network_config.get("host", "192.168.1.100")
                port = self.network_config.get("port", 9100)
                logger.info(f"Conectando a impresora de red {host}:{port}")
                self.printer = Network(host, port)

            else:
                raise ValueError(f"Tipo de conexion no soportado: {self.connection_type}")

            self.connected = True
            logger.info("Impresora ESC/POS conectada exitosamente")

        except Exception as e:
            self.connected = False
            logger.error(f"Error al conectar impresora ESC/POS: {e}")
            raise

    def disconnect(self):
        """Cierra la conexion con la impresora"""
        if self.printer:
            try:
                self.printer.close()
            except Exception as e:
                logger.warning(f"Error al cerrar impresora: {e}")
            finally:
                self.printer = None
                self.connected = False

    def print_label(self, label_data: dict):
        """Imprime una etiqueta usando comandos ESC/POS"""
        if not self.is_connected():
            raise RuntimeError("Impresora no conectada")

        try:
            p = self.printer

            # Inicializar impresora
            p.set(align="center")

            # Imprimir lineas de texto
            for line in label_data.get("text_lines", []):
                if "===" in line or "---" in line:
                    # Lineas decorativas
                    p.set(align="center")
                    p.text(line + "\n")
                elif "***" in line:
                    # Codigo de rastreo destacado
                    p.set(align="center", text_type="B", width=2, height=2)
                    p.text(line + "\n")
                    p.set(text_type="normal", width=1, height=1)
                elif line.startswith("Cliente:") or line.startswith("Tel:") or \
                     line.startswith("Destino:") or line.startswith("Vendedor:"):
                    # Datos del paquete
                    p.set(align="left")
                    p.text(line + "\n")
                else:
                    p.set(align="center")
                    p.text(line + "\n")

            # Imprimir codigo de barras
            barcode = label_data.get("barcode")
            if barcode:
                p.set(align="center")
                try:
                    p.barcode(barcode, "CODE128", width=2, height=60, pos="BELOW")
                except Exception as e:
                    logger.warning(f"Error al imprimir codigo de barras: {e}")

            # Cortar papel
            p.cut()

            logger.debug(f"Etiqueta impresa: {barcode}")

        except Exception as e:
            logger.error(f"Error al imprimir etiqueta: {e}")
            raise

    def is_connected(self) -> bool:
        """Retorna True si la impresora esta conectada"""
        return self.connected and self.printer is not None
