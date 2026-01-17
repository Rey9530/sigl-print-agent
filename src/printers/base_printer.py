"""
Clase base abstracta para impresoras
"""

from abc import ABC, abstractmethod
import logging

logger = logging.getLogger("Printer")


class BasePrinter(ABC):
    """Clase base para todas las impresoras"""

    def __init__(self):
        self.connected = False

    @abstractmethod
    def connect(self):
        """Establece conexion con la impresora"""
        pass

    @abstractmethod
    def disconnect(self):
        """Cierra la conexion con la impresora"""
        pass

    @abstractmethod
    def print_label(self, label_data: dict):
        """
        Imprime una etiqueta.

        Args:
            label_data: Diccionario con los datos de la etiqueta:
                - text_lines: Lista de lineas de texto
                - barcode: Codigo para el codigo de barras
                - barcode_type: Tipo de codigo de barras (CODE128, EAN13, etc.)
                - qr_code: Codigo para QR (opcional)
        """
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """Retorna True si la impresora esta conectada"""
        pass

    def test_print(self):
        """Imprime una etiqueta de prueba"""
        test_label = {
            "text_lines": [
                "================================",
                "      ETIQUETA DE PRUEBA",
                "================================",
                "",
                "      *** TEST01 ***",
                "",
                "Si puede leer esto,",
                "la impresora funciona!",
                "",
                "================================",
            ],
            "barcode": "TEST01",
            "barcode_type": "CODE128",
        }
        self.print_label(test_label)
