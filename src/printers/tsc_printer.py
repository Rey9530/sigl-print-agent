"""
Impresora TSC TSPL
Soporta conexion USB, serial, red y Windows (spooler)
Compatible con TSC TE200 y modelos similares
"""

import logging
import socket
import sys
from typing import Optional

from .base_printer import BasePrinter

# Importar label_formatter para generar TSPL
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from label_formatter import LabelFormatter

logger = logging.getLogger("TscPrinter")


class TscPrinter(BasePrinter):
    """Impresora TSC que usa lenguaje TSPL"""

    def __init__(
        self,
        connection_type: str = "usb",
        usb_config: dict = None,
        network_config: dict = None,
        serial_config: dict = None,
        windows_config: dict = None,
        use_zpl_emulation: bool = False,
    ):
        super().__init__()
        self.connection_type = connection_type
        self.usb_config = usb_config or {}
        self.network_config = network_config or {}
        self.serial_config = serial_config or {}
        self.windows_config = windows_config or {}
        self.use_zpl_emulation = use_zpl_emulation
        self.socket = None
        self.serial_port = None
        self.usb_device = None
        self.usb_endpoint_out = None
        self.windows_printer_name = None
        self.formatter = LabelFormatter()

        # Conectar automaticamente
        self.connect()

    def connect(self):
        """Establece conexion con la impresora TSC"""
        try:
            if self.connection_type == "usb":
                self._connect_usb()

            elif self.connection_type == "network":
                host = self.network_config.get("host", "192.168.1.100")
                port = self.network_config.get("port", 9100)

                logger.info(f"Conectando a impresora TSC {host}:{port}")
                self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.socket.settimeout(10)
                self.socket.connect((host, port))
                self.connected = True
                logger.info("Impresora TSC conectada exitosamente (red)")

            elif self.connection_type == "serial":
                try:
                    import serial
                except ImportError:
                    raise RuntimeError("pyserial no instalado. Ejecute: pip install pyserial")

                port = self.serial_config.get("port", "COM1")
                baudrate = self.serial_config.get("baudrate", 9600)

                logger.info(f"Conectando a impresora TSC via serial {port}")
                self.serial_port = serial.Serial(
                    port=port,
                    baudrate=baudrate,
                    timeout=10,
                )
                self.connected = True
                logger.info("Impresora TSC conectada exitosamente (serial)")

            elif self.connection_type == "windows":
                self._connect_windows()

            else:
                raise ValueError(
                    f"Tipo de conexion no soportado para TSC: {self.connection_type}"
                )

        except Exception as e:
            self.connected = False
            logger.error(f"Error al conectar impresora TSC: {e}")
            raise

    def _connect_windows(self):
        """Conecta a la impresora via Windows Print Spooler"""
        if sys.platform != "win32":
            raise RuntimeError("Conexion 'windows' solo disponible en Windows")

        try:
            import win32print
        except ImportError:
            raise RuntimeError("pywin32 no instalado. Ejecute: pip install pywin32")

        printer_name = self.windows_config.get("printer_name", "TSCTE200")

        # Verificar que la impresora existe
        printers = [p[2] for p in win32print.EnumPrinters(win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS)]

        print(f"[TSC] Impresoras disponibles en Windows: {printers}")

        if printer_name not in printers:
            raise RuntimeError(
                f"Impresora '{printer_name}' no encontrada. "
                f"Impresoras disponibles: {printers}"
            )

        self.windows_printer_name = printer_name
        self.connected = True
        print(f"[TSC] Impresora Windows configurada: {printer_name}")

    def _connect_usb(self):
        """Conecta a la impresora via USB usando pyusb"""
        try:
            import usb.core
            import usb.util
        except ImportError:
            raise RuntimeError("pyusb no instalado. Ejecute: pip install pyusb")

        vendor_id = self.usb_config.get("vendor_id", 0x1203)
        product_id = self.usb_config.get("product_id", 0x0001)

        # Convertir si viene como string hex
        if isinstance(vendor_id, str):
            vendor_id = int(vendor_id, 16) if vendor_id.startswith("0x") else int(vendor_id)
        if isinstance(product_id, str):
            product_id = int(product_id, 16) if product_id.startswith("0x") else int(product_id)

        logger.info(f"Buscando impresora TSC USB (VID:{vendor_id:04x} PID:{product_id:04x})")

        self.usb_device = usb.core.find(idVendor=vendor_id, idProduct=product_id)

        if self.usb_device is None:
            raise RuntimeError(
                f"Impresora TSC no encontrada (VID:0x{vendor_id:04x} PID:0x{product_id:04x}). "
                "Verifique que este conectada y que el driver este correctamente instalado."
            )

        # Intentar tomar control del dispositivo
        try:
            if self.usb_device.is_kernel_driver_active(0):
                self.usb_device.detach_kernel_driver(0)
        except (usb.core.USBError, NotImplementedError):
            # En Windows esto puede fallar, lo cual es esperado
            pass

        # Configurar dispositivo
        try:
            self.usb_device.set_configuration()
        except usb.core.USBError:
            # Ya puede estar configurado
            pass

        # Buscar endpoint de salida (OUT)
        cfg = self.usb_device.get_active_configuration()
        intf = cfg[(0, 0)]

        self.usb_endpoint_out = usb.util.find_descriptor(
            intf,
            custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress)
            == usb.util.ENDPOINT_OUT,
        )

        if self.usb_endpoint_out is None:
            raise RuntimeError("No se encontro endpoint de salida USB")

        self.connected = True
        logger.info("Impresora TSC conectada exitosamente (USB)")

    def disconnect(self):
        """Cierra la conexion con la impresora"""
        try:
            if self.socket:
                self.socket.close()
                self.socket = None
            if self.serial_port:
                self.serial_port.close()
                self.serial_port = None
            if self.usb_device:
                try:
                    import usb.util
                    usb.util.dispose_resources(self.usb_device)
                except Exception:
                    pass
                self.usb_device = None
                self.usb_endpoint_out = None
        except Exception as e:
            logger.warning(f"Error al cerrar conexion TSC: {e}")
        finally:
            self.connected = False

    def print_label(self, label_data: dict):
        """
        Imprime una etiqueta usando comandos TSPL.

        Extrae los datos y genera el codigo TSPL correspondiente.
        Si use_zpl_emulation esta activo, usa ZPL en su lugar.
        """
        if not self.is_connected():
            raise RuntimeError("Impresora TSC no conectada")

        try:
            # Extraer datos de la etiqueta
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

            # Generar TSPL o ZPL segun configuracion
            if self.use_zpl_emulation:
                label_code = self.formatter.format_zpl(
                    codigo_rastreo=barcode,
                    cliente=cliente,
                    telefono=telefono,
                    destino=destino,
                    vendedor=vendedor,
                    punto_nombre=punto_nombre,
                    fecha=fecha,
                )
                logger.debug("Usando emulacion ZPL para TSC")
            else:
                label_code = self.formatter.format_tspl(
                    codigo_rastreo=barcode,
                    cliente=cliente,
                    telefono=telefono,
                    destino=destino,
                    vendedor=vendedor,
                    punto_nombre=punto_nombre,
                    fecha=fecha,
                )

            # Enviar a la impresora
            print(f"[TSC] Codigo TSPL generado ({len(label_code)} bytes):")
            print("----- INICIO TSPL -----")
            print(label_code)
            print("----- FIN TSPL -----")
            print(f"[TSC] Enviando a impresora via {self.connection_type}...")
            self._send_data(label_code.encode("utf-8"))
            print(f"[TSC] Etiqueta enviada exitosamente: {barcode}")

        except Exception as e:
            print(f"[TSC] ERROR al imprimir etiqueta: {e}")
            import traceback
            traceback.print_exc()
            raise

    def print_raw_tspl(self, tspl: str):
        """Envia codigo TSPL directamente a la impresora"""
        if not self.is_connected():
            raise RuntimeError("Impresora TSC no conectada")

        self._send_data(tspl.encode("utf-8"))

    def _send_data(self, data: bytes):
        """Envia datos a la impresora"""
        print(f"[TSC] _send_data: {len(data)} bytes")
        try:
            if self.socket:
                print("[TSC] Enviando via socket...")
                self.socket.sendall(data)
                print("[TSC] Socket: datos enviados")
            elif self.serial_port:
                print(f"[TSC] Enviando via serial port: {self.serial_port.name}")
                bytes_written = self.serial_port.write(data)
                self.serial_port.flush()
                print(f"[TSC] Serial: {bytes_written} bytes escritos")
            elif self.usb_endpoint_out:
                print("[TSC] Enviando via USB...")
                self.usb_endpoint_out.write(data)
                print("[TSC] USB: datos enviados")
            elif self.windows_printer_name:
                print(f"[TSC] Enviando via Windows Spooler: {self.windows_printer_name}")
                self._send_windows(data)
                print("[TSC] Windows: datos enviados")
            else:
                print("[TSC] ERROR: No hay conexion activa!")
        except Exception as e:
            print(f"[TSC] ERROR en _send_data: {e}")
            import traceback
            traceback.print_exc()
            self.connected = False
            raise RuntimeError(f"Error al enviar datos a impresora TSC: {e}")

    def _send_windows(self, data: bytes):
        """Envia datos RAW a la impresora via Windows Print Spooler"""
        import win32print

        # Abrir la impresora
        hPrinter = win32print.OpenPrinter(self.windows_printer_name)
        try:
            # Iniciar documento RAW
            hJob = win32print.StartDocPrinter(hPrinter, 1, ("SIGL Label", None, "RAW"))
            try:
                win32print.StartPagePrinter(hPrinter)
                win32print.WritePrinter(hPrinter, data)
                win32print.EndPagePrinter(hPrinter)
            finally:
                win32print.EndDocPrinter(hPrinter)
        finally:
            win32print.ClosePrinter(hPrinter)

    def is_connected(self) -> bool:
        """Retorna True si la impresora esta conectada"""
        if self.connection_type == "network":
            return self.connected and self.socket is not None
        elif self.connection_type == "serial":
            return self.connected and self.serial_port is not None
        elif self.connection_type == "usb":
            return self.connected and self.usb_device is not None
        elif self.connection_type == "windows":
            return self.connected and self.windows_printer_name is not None
        return False

    def calibrate(self):
        """Envia comando de calibracion a la impresora TSC"""
        if not self.is_connected():
            raise RuntimeError("Impresora TSC no conectada")

        # Comando TSPL para calibracion automatica
        calibration_cmd = "GAPDETECT\n"
        self._send_data(calibration_cmd.encode("utf-8"))
        logger.info("Comando de calibracion enviado")

    def feed(self, count: int = 1):
        """Avanza etiquetas"""
        if not self.is_connected():
            raise RuntimeError("Impresora TSC no conectada")

        feed_cmd = f"FORMFEED\n" * count
        self._send_data(feed_cmd.encode("utf-8"))
