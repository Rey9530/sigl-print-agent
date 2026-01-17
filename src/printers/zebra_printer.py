"""
Impresora Zebra ZPL
Soporta conexion de red y serial
"""

import logging
import socket
from typing import Optional

from .base_printer import BasePrinter

# Importar label_formatter para generar ZPL
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from label_formatter import LabelFormatter

logger = logging.getLogger("ZebraPrinter")


class ZebraPrinter(BasePrinter):
    """Impresora Zebra que usa lenguaje ZPL"""

    def __init__(
        self,
        connection_type: str = "network",
        network_config: dict = None,
        serial_config: dict = None,
    ):
        super().__init__()
        self.connection_type = connection_type
        self.network_config = network_config or {}
        self.serial_config = serial_config or {}
        self.socket = None
        self.serial_port = None
        self.formatter = LabelFormatter()

        # Conectar automaticamente
        self.connect()

    def connect(self):
        """Establece conexion con la impresora Zebra"""
        try:
            if self.connection_type == "network":
                host = self.network_config.get("host", "192.168.1.100")
                port = self.network_config.get("port", 9100)

                logger.info(f"Conectando a impresora Zebra {host}:{port}")
                self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.socket.settimeout(10)
                self.socket.connect((host, port))
                self.connected = True
                logger.info("Impresora Zebra conectada exitosamente (red)")

            elif self.connection_type == "serial":
                try:
                    import serial
                except ImportError:
                    raise RuntimeError("pyserial no instalado. Ejecute: pip install pyserial")

                port = self.serial_config.get("port", "COM1")
                baudrate = self.serial_config.get("baudrate", 9600)

                logger.info(f"Conectando a impresora Zebra via serial {port}")
                self.serial_port = serial.Serial(
                    port=port,
                    baudrate=baudrate,
                    timeout=10,
                )
                self.connected = True
                logger.info("Impresora Zebra conectada exitosamente (serial)")

            else:
                raise ValueError(
                    f"Tipo de conexion no soportado para Zebra: {self.connection_type}"
                )

        except Exception as e:
            self.connected = False
            logger.error(f"Error al conectar impresora Zebra: {e}")
            raise

    def disconnect(self):
        """Cierra la conexion con la impresora"""
        try:
            if self.socket:
                self.socket.close()
                self.socket = None
            if self.serial_port:
                self.serial_port.close()
                self.serial_port = None
        except Exception as e:
            logger.warning(f"Error al cerrar conexion Zebra: {e}")
        finally:
            self.connected = False

    def print_label(self, label_data: dict):
        """
        Imprime una etiqueta usando comandos ZPL.

        Extrae los datos y genera el codigo ZPL correspondiente.
        """
        if not self.is_connected():
            raise RuntimeError("Impresora Zebra no conectada")

        try:
            # Extraer datos de la etiqueta
            # Los datos vienen en text_lines, necesitamos parsearlos
            text_lines = label_data.get("text_lines", [])
            barcode = label_data.get("barcode", "")

            # Extraer informacion de las lineas de texto
            punto_nombre = ""
            cliente = ""
            telefono = ""
            destino = ""
            vendedor = ""
            fecha = ""

            for line in text_lines:
                if line.startswith("Cliente:"):
                    cliente = line.replace("Cliente:", "").strip()
                elif line.startswith("Tel:"):
                    telefono = line.replace("Tel:", "").strip()
                elif line.startswith("Destino:"):
                    destino = line.replace("Destino:", "").strip()
                elif line.startswith("Vendedor:"):
                    vendedor = line.replace("Vendedor:", "").strip()
                elif "/" in line and ":" in line and len(line) < 20:
                    fecha = line.strip()
                elif "SIGL" not in line and "===" not in line and "---" not in line and "***" not in line:
                    if not punto_nombre and line.strip():
                        punto_nombre = line.strip()

            # Generar ZPL
            zpl = self.formatter.format_zpl(
                codigo_rastreo=barcode,
                cliente=cliente,
                telefono=telefono,
                destino=destino,
                vendedor=vendedor,
                punto_nombre=punto_nombre,
                fecha=fecha,
            )

            # Enviar a la impresora
            self._send_data(zpl.encode("utf-8"))
            logger.debug(f"Etiqueta ZPL enviada: {barcode}")

        except Exception as e:
            logger.error(f"Error al imprimir etiqueta ZPL: {e}")
            raise

    def print_raw_zpl(self, zpl: str):
        """Envia codigo ZPL directamente a la impresora"""
        if not self.is_connected():
            raise RuntimeError("Impresora Zebra no conectada")

        self._send_data(zpl.encode("utf-8"))

    def _send_data(self, data: bytes):
        """Envia datos a la impresora"""
        try:
            if self.socket:
                self.socket.sendall(data)
            elif self.serial_port:
                self.serial_port.write(data)
        except Exception as e:
            self.connected = False
            raise RuntimeError(f"Error al enviar datos a impresora Zebra: {e}")

    def is_connected(self) -> bool:
        """Retorna True si la impresora esta conectada"""
        if self.connection_type == "network":
            return self.connected and self.socket is not None
        elif self.connection_type == "serial":
            return self.connected and self.serial_port is not None
        return False
