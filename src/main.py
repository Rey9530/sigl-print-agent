#!/usr/bin/env python3
"""
Print Agent para SIGL Encomiendas
Servicio local que escucha eventos WebSocket y envia etiquetas a la impresora
"""

import sys
import os
import signal
import logging
from pathlib import Path

import yaml

# Agregar el directorio src al path
sys.path.insert(0, str(Path(__file__).parent))

from websocket_client import WebSocketClient
from print_queue import PrintQueue
from label_formatter import LabelFormatter
from printers import create_printer


def load_config(config_path: str = None) -> dict:
    """Carga la configuracion desde el archivo YAML"""
    if config_path is None:
        # Buscar config.yaml en la carpeta config relativa al script
        base_dir = Path(__file__).parent.parent
        config_path = base_dir / "config" / "config.yaml"

    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def setup_logging(config: dict):
    """Configura el sistema de logging"""
    log_config = config.get("logging", {})
    level = getattr(logging, log_config.get("level", "INFO").upper())

    handlers = [logging.StreamHandler(sys.stdout)]

    log_file = log_config.get("file")
    if log_file:
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))

    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=handlers,
    )


def main():
    """Punto de entrada principal del Print Agent"""
    print("=" * 50)
    print("  SIGL Print Agent")
    print("  Sistema de Impresion Automatica de Etiquetas")
    print("=" * 50)
    print()

    # Cargar configuracion
    try:
        config = load_config()
    except FileNotFoundError:
        print("ERROR: No se encontro el archivo config/config.yaml")
        print("Copie config.yaml.example a config.yaml y configure los valores.")
        sys.exit(1)
    except yaml.YAMLError as e:
        print(f"ERROR: Error al parsear config.yaml: {e}")
        sys.exit(1)

    # Configurar logging
    setup_logging(config)
    logger = logging.getLogger("PrintAgent")

    print("Configuracion cargada correctamente")
    print(f"Servidor: {config['server']['url']}")
    print(f"Punto de servicio ID: {config['punto']['id']}")
    print(f"Tipo de impresora: {config['printer']['type']}")
    print(f"Conexion: {config['printer']['connection']}")

    # Crear la impresora
    try:
        printer = create_printer(config["printer"])
        print("Impresora inicializada correctamente")
    except Exception as e:
        logger.error(f"Error al inicializar impresora: {e}")
        logger.warning("Continuando en modo simulacion (sin impresora real)")
        printer = None

    # Crear formateador de etiquetas
    formatter = LabelFormatter()

    # Crear cola de impresion
    queue_config = config.get("queue", {})
    print_queue = PrintQueue(
        printer=printer,
        formatter=formatter,
        max_retries=queue_config.get("max_retries", 3),
        retry_delay=queue_config.get("retry_delay", 2000) / 1000,  # Convertir a segundos
    )

    # Crear cliente WebSocket
    ws_client = WebSocketClient(
        server_url=config["server"]["url"],
        namespace=config["server"]["namespace"],
        punto_id=config["punto"]["id"],
        print_queue=print_queue,
    )

    # Manejador de señales para cierre graceful
    def signal_handler(sig, frame):
        print("Recibida señal de cierre. Cerrando...")
        ws_client.disconnect()
        print_queue.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Iniciar la cola de impresion
    print_queue.start()

    # Conectar al servidor WebSocket
    print("Conectando al servidor WebSocket...")
    print("(El mensaje de conexión aparecerá cuando se establezca la conexión)")
    try:
        ws_client.connect()
    except KeyboardInterrupt:
        print("Interrupcion por teclado. Cerrando...")
        ws_client.disconnect()
        print_queue.stop()


if __name__ == "__main__":
    main()
