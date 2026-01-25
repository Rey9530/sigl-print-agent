"""
Formateador de etiquetas para impresion
"""

import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger("LabelFormatter")


class LabelFormatter:
    """Formatea los datos de la etiqueta para diferentes tipos de impresoras"""

    def __init__(self, width: int = 32):
        """
        Args:
            width: Ancho de la etiqueta en caracteres (para impresoras de 58mm usa 32,
                   para 80mm usa 48)
        """
        self.width = width

    def format_label(
        self,
        codigo_rastreo: str,
        cliente: Optional[str] = None,
        telefono: Optional[str] = None,
        destino: Optional[str] = None,
        vendedor: Optional[str] = None,
        punto_nombre: Optional[str] = None,
        fecha: Optional[str] = None,
    ) -> dict:
        """
        Formatea los datos para imprimir la etiqueta.

        Retorna un diccionario con:
        - text_lines: Lista de lineas de texto
        - barcode: Codigo para el codigo de barras
        - qr_code: Codigo para QR (opcional)
        """
        # Formatear fecha
        if fecha:
            try:
                dt = datetime.fromisoformat(fecha.replace("Z", "+00:00"))
                fecha_formateada = dt.strftime("%d/%m/%Y %H:%M")
            except (ValueError, AttributeError):
                fecha_formateada = fecha
        else:
            fecha_formateada = datetime.now().strftime("%d/%m/%Y %H:%M")

        # Construir lineas de texto
        lines = []

        # Encabezado
        lines.append(self._center("=" * self.width))
        lines.append(self._center("SIGL ENCOMIENDAS"))
        if punto_nombre:
            lines.append(self._center(punto_nombre))
        lines.append(self._center("-" * self.width))

        # Codigo de rastreo destacado
        lines.append("")
        lines.append(self._center(f"*** {codigo_rastreo} ***"))
        lines.append("")

        # Datos del paquete
        if cliente:
            lines.append(f"Cliente: {self._truncate(cliente, self.width - 9)}")
        if telefono:
            lines.append(f"Tel: {telefono}")
        if destino:
            lines.append(f"Destino: {self._truncate(destino, self.width - 9)}")
        if vendedor:
            lines.append(f"Vendedor: {self._truncate(vendedor, self.width - 10)}")

        # Pie
        lines.append(self._center("-" * self.width))
        lines.append(self._center(fecha_formateada))
        lines.append(self._center("=" * self.width))
        lines.append("")  # Linea en blanco al final

        return {
            "text_lines": lines,
            "barcode": codigo_rastreo,
            "barcode_type": "CODE128",
            "qr_code": codigo_rastreo,
        }

    def _center(self, text: str) -> str:
        """Centra el texto al ancho de la etiqueta"""
        return text.center(self.width)

    def _truncate(self, text: str, max_length: int) -> str:
        """Trunca el texto si excede el largo maximo"""
        if len(text) <= max_length:
            return text
        return text[: max_length - 3] + "..."

    def format_zpl(
        self,
        codigo_rastreo: str,
        cliente: Optional[str] = None,
        telefono: Optional[str] = None,
        destino: Optional[str] = None,
        vendedor: Optional[str] = None,
        punto_nombre: Optional[str] = None,
        fecha: Optional[str] = None,
    ) -> str:
        """
        Genera codigo ZPL para impresoras Zebra.
        Las coordenadas estan calibradas para etiquetas de 50x25mm
        """
        # Formatear fecha
        if fecha:
            try:
                dt = datetime.fromisoformat(fecha.replace("Z", "+00:00"))
                fecha_formateada = dt.strftime("%d/%m/%Y %H:%M")
            except (ValueError, AttributeError):
                fecha_formateada = fecha
        else:
            fecha_formateada = datetime.now().strftime("%d/%m/%Y %H:%M")

        # Limpiar valores None
        cliente = cliente or ""
        telefono = telefono or ""
        destino = destino or ""
        vendedor = vendedor or ""
        punto_nombre = punto_nombre or "SIGL"

        # Construir ZPL
        zpl = f"""^XA
^FO20,20^A0N,30,30^FDSIGL ENCOMIENDAS^FS
^FO20,55^A0N,20,20^FD{punto_nombre[:20]}^FS
^FO20,85^GB360,2,2^FS
^FO100,100^A0N,50,50^FD{codigo_rastreo}^FS
^FO60,160^BY2
^BCN,80,Y,N,N
^FD{codigo_rastreo}^FS
^FO20,260^A0N,20,20^FDCliente: {cliente[:25]}^FS
^FO20,285^A0N,20,20^FDTel: {telefono}^FS
^FO20,310^A0N,20,20^FDDestino: {destino[:25]}^FS
^FO20,335^A0N,20,20^FDVendedor: {vendedor[:25]}^FS
^FO20,365^GB360,2,2^FS
^FO120,380^A0N,18,18^FD{fecha_formateada}^FS
^XZ"""
        return zpl

    def format_tspl(
        self,
        codigo_rastreo: str,
        cliente: Optional[str] = None,
        telefono: Optional[str] = None,
        destino: Optional[str] = None,
        vendedor: Optional[str] = None,
        punto_nombre: Optional[str] = None,
        fecha: Optional[str] = None,
    ) -> str:
        """
        Genera codigo TSPL para impresoras TSC.
        Las coordenadas estan calibradas para etiquetas de 50x25mm a 203 dpi
        """
        # Formatear fecha
        if fecha:
            try:
                dt = datetime.fromisoformat(fecha.replace("Z", "+00:00"))
                fecha_formateada = dt.strftime("%d/%m/%Y %H:%M")
            except (ValueError, AttributeError):
                fecha_formateada = fecha
        else:
            fecha_formateada = datetime.now().strftime("%d/%m/%Y %H:%M")

        # Limpiar valores None y truncar
        cliente = (cliente or "")[:25]
        telefono = (telefono or "")[:15]
        destino = (destino or "")[:25]
        vendedor = (vendedor or "")[:25]
        punto_nombre = (punto_nombre or "SIGL")[:20]

        # Construir TSPL
        # SIZE: ancho x alto en mm
        # GAP: espacio entre etiquetas
        # DIRECTION: 1 = normal
        # CLS: limpiar buffer
        # TEXT x,y,"font",rotation,x-mul,y-mul,"contenido"
        # BARCODE x,y,"tipo",altura,legible,rotacion,estrecho,ancho,"datos"
        # PRINT: numero de copias
        tspl = f"""SIZE 50 mm, 25 mm
GAP 3 mm, 0 mm
DIRECTION 1
CLS
TEXT 20,10,"3",0,1,1,"SIGL ENCOMIENDAS"
TEXT 20,35,"2",0,1,1,"{punto_nombre}"
TEXT 20,55,"1",0,1,1,"--------------------------------"
TEXT 80,75,"4",0,1,1,"{codigo_rastreo}"
BARCODE 60,100,"128",50,1,0,2,2,"{codigo_rastreo}"
TEXT 20,160,"2",0,1,1,"Cliente: {cliente}"
TEXT 20,180,"2",0,1,1,"Tel: {telefono}"
TEXT 20,200,"2",0,1,1,"Destino: {destino}"
TEXT 20,220,"2",0,1,1,"Vendedor: {vendedor}"
TEXT 20,240,"1",0,1,1,"--------------------------------"
TEXT 100,255,"2",0,1,1,"{fecha_formateada}"
PRINT 1
"""
        return tspl
