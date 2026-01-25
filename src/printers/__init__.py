"""
Modulo de impresoras para el Print Agent
"""

from .base_printer import BasePrinter
from .escpos_printer import EscPosPrinter
from .zebra_printer import ZebraPrinter
from .tsc_printer import TscPrinter


def create_printer(config: dict):
    """
    Factory para crear la impresora correcta segun la configuracion.

    Args:
        config: Diccionario con la configuracion de la impresora

    Returns:
        Instancia de la impresora configurada
    """
    printer_type = config.get("type", "escpos").lower()
    connection = config.get("connection", "usb").lower()

    if printer_type == "escpos":
        return EscPosPrinter(
            connection_type=connection,
            usb_config=config.get("usb", {}),
            serial_config=config.get("serial", {}),
            network_config=config.get("network", {}),
        )
    elif printer_type == "zebra":
        return ZebraPrinter(
            connection_type=connection,
            network_config=config.get("network", {}),
            serial_config=config.get("serial", {}),
        )
    elif printer_type == "tsc":
        return TscPrinter(
            connection_type=connection,
            usb_config=config.get("usb", {}),
            network_config=config.get("network", {}),
            serial_config=config.get("serial", {}),
            windows_config=config.get("windows", {}),
        )
    else:
        raise ValueError(f"Tipo de impresora no soportado: {printer_type}")


__all__ = ["BasePrinter", "EscPosPrinter", "ZebraPrinter", "TscPrinter", "create_printer"]
