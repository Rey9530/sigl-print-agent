#!/usr/bin/env python3
"""
SIGL Print Agent - Servidor Web de Configuracion
Servidor ligero que se ejecuta solo durante la configuracion
"""

import json
import os
import socket
import sys
import threading
import webbrowser
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

# Agregar directorio src al path
BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR / "src"))

from config_schema import (
    Config, ServerConfig, PuntoConfig, PrinterConfig,
    UsbConfig, SerialConfig, NetworkConfig, WindowsConfig, QueueConfig, LoggingConfig
)
from printer_discovery import discover_all, test_usb_printer, test_serial_port, test_network_printer, test_windows_printer

CONFIG_PATH = BASE_DIR / "config" / "config.yaml"
DEFAULT_CONFIG_PATH = BASE_DIR / "config" / "config.yaml.default"
TEMPLATES_DIR = Path(__file__).parent / "templates"

# Variable global para controlar el cierre del servidor
server_should_stop = False
http_server = None


def find_available_port(start_port: int = 8765, max_attempts: int = 100) -> int:
    """Encuentra un puerto disponible"""
    for port in range(start_port, start_port + max_attempts):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.bind(('127.0.0.1', port))
            sock.close()
            return port
        except OSError:
            continue
    raise RuntimeError("No se encontro un puerto disponible")


def generate_yaml_content(config: dict) -> str:
    """Genera el contenido YAML con comentarios explicativos"""
    lines = [
        "# Configuracion del Print Agent para SIGL Encomiendas",
        "# Generado automaticamente por el configurador web",
        "",
        "server:",
        f"  # URL del servidor backend",
        f"  url: \"{config['server']['url']}\"",
        f"  # Namespace del WebSocket",
        f"  namespace: \"{config['server']['namespace']}\"",
        "",
        "punto:",
        f"  # ID del punto de servicio (debe coincidir con la BD)",
        f"  id: {config['punto']['id']}",
        "",
        "printer:",
        f"  # Tipo de impresora: escpos | zebra | tsc",
        f"  type: \"{config['printer']['type']}\"",
        f"  # Tipo de conexion: usb | serial | network",
        f"  connection: \"{config['printer']['connection']}\"",
        "",
    ]

    # Configuracion USB
    if config['printer'].get('usb'):
        usb = config['printer']['usb']
        lines.extend([
            "  # Configuracion USB",
            "  usb:",
            f"    vendor_id: {usb['vendor_id']}",
            f"    product_id: {usb['product_id']}",
            "",
        ])

    # Configuracion Serial
    if config['printer'].get('serial'):
        serial = config['printer']['serial']
        lines.extend([
            "  # Configuracion serial",
            "  serial:",
            f"    port: \"{serial['port']}\"",
            f"    baudrate: {serial['baudrate']}",
            "",
        ])

    # Configuracion Network
    if config['printer'].get('network'):
        network = config['printer']['network']
        lines.extend([
            "  # Configuracion de red",
            "  network:",
            f"    host: \"{network['host']}\"",
            f"    port: {network['port']}",
            "",
        ])

    # Configuracion Windows
    if config['printer'].get('windows'):
        windows = config['printer']['windows']
        lines.extend([
            "  # Configuracion Windows (spooler)",
            "  windows:",
            f"    printer_name: \"{windows['printer_name']}\"",
            "",
        ])

    # Queue y Logging
    lines.extend([
        "queue:",
        f"  # Numero maximo de reintentos al fallar impresion",
        f"  max_retries: {config['queue']['max_retries']}",
        f"  # Delay entre reintentos en milisegundos",
        f"  retry_delay: {config['queue']['retry_delay']}",
        "",
        "logging:",
        f"  # Nivel de logging: DEBUG | INFO | WARNING | ERROR",
        f"  level: \"{config['logging']['level']}\"",
    ])

    if config['logging'].get('file'):
        lines.append(f"  # Archivo de log")
        lines.append(f"  file: \"{config['logging']['file']}\"")

    lines.append("")

    return "\n".join(lines)


class ConfigHandler(SimpleHTTPRequestHandler):
    """Handler HTTP para la configuracion web"""

    def log_message(self, format, *args):
        """Suprime logs de requests"""
        pass

    def send_json_response(self, data: dict, status: int = 200):
        """Envia respuesta JSON"""
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def send_html_response(self, content: str, status: int = 200):
        """Envia respuesta HTML"""
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(content.encode('utf-8'))

    def do_OPTIONS(self):
        """Maneja preflight CORS"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        """Maneja requests GET"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        if path == '/' or path == '/index.html':
            # Servir pagina principal
            try:
                with open(TEMPLATES_DIR / 'config.html', 'r', encoding='utf-8') as f:
                    content = f.read()
                self.send_html_response(content)
            except FileNotFoundError:
                self.send_html_response("<h1>Error: Template no encontrado</h1>", 500)

        elif path == '/api/discover-printers':
            # API: Descubrir impresoras
            devices = discover_all()
            self.send_json_response(devices)

        elif path == '/api/current-config':
            # API: Obtener configuracion actual
            try:
                import yaml
                with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                self.send_json_response({'success': True, 'config': config})
            except FileNotFoundError:
                self.send_json_response({'success': False, 'error': 'No existe configuracion'})
            except Exception as e:
                self.send_json_response({'success': False, 'error': str(e)})

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        """Maneja requests POST"""
        global server_should_stop

        parsed_path = urlparse(self.path)
        path = parsed_path.path

        # Leer body
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')

        try:
            data = json.loads(body) if body else {}
        except json.JSONDecodeError:
            self.send_json_response({'success': False, 'error': 'JSON invalido'}, 400)
            return

        if path == '/api/test-connection':
            # API: Probar conexion a impresora
            connection_type = data.get('connection')
            success = False

            if connection_type == 'usb':
                vendor_id = data.get('vendor_id')
                product_id = data.get('product_id')
                if vendor_id and product_id:
                    # Convertir hex strings si es necesario
                    if isinstance(vendor_id, str):
                        vendor_id = int(vendor_id, 16) if vendor_id.startswith('0x') else int(vendor_id)
                    if isinstance(product_id, str):
                        product_id = int(product_id, 16) if product_id.startswith('0x') else int(product_id)
                    success = test_usb_printer(vendor_id, product_id)

            elif connection_type == 'serial':
                port = data.get('port')
                baudrate = data.get('baudrate', 9600)
                if port:
                    success = test_serial_port(port, baudrate)

            elif connection_type == 'network':
                host = data.get('host')
                port = data.get('port', 9100)
                if host:
                    success = test_network_printer(host, port)

            elif connection_type == 'windows':
                printer_name = data.get('printer_name')
                if printer_name:
                    success = test_windows_printer(printer_name)

            self.send_json_response({'success': success})

        elif path == '/api/test-websocket':
            # API: Probar conexion WebSocket al servidor
            server_url = data.get('url', '')
            namespace = data.get('namespace', '/recepciones')

            if not server_url:
                self.send_json_response({
                    'success': False,
                    'message': 'URL del servidor no proporcionada'
                }, 400)
                return

            try:
                import socketio
                sio = socketio.Client()

                # Intentar conectar con timeout
                sio.connect(server_url, namespaces=[namespace], wait_timeout=5)
                sio.disconnect()

                self.send_json_response({
                    'success': True,
                    'message': f'Conexion exitosa a {server_url}{namespace}'
                })

            except Exception as e:
                self.send_json_response({
                    'success': False,
                    'message': f'No se pudo conectar: {str(e)}'
                })

        elif path == '/api/save-config':
            # API: Guardar configuracion
            try:
                # Validar con Pydantic
                printer_data = {
                    'type': data.get('printer_type', 'escpos'),
                    'connection': data.get('connection', 'usb'),
                }

                if printer_data['connection'] == 'usb':
                    printer_data['usb'] = {
                        'vendor_id': data.get('usb_vendor_id', '0x04b8'),
                        'product_id': data.get('usb_product_id', '0x0202'),
                    }
                elif printer_data['connection'] == 'serial':
                    printer_data['serial'] = {
                        'port': data.get('serial_port', 'COM1'),
                        'baudrate': int(data.get('serial_baudrate', 9600)),
                    }
                elif printer_data['connection'] == 'network':
                    printer_data['network'] = {
                        'host': data.get('network_host', '192.168.1.100'),
                        'port': int(data.get('network_port', 9100)),
                    }
                elif printer_data['connection'] == 'windows':
                    printer_data['windows'] = {
                        'printer_name': data.get('windows_printer_name', ''),
                    }

                config = Config(
                    server=ServerConfig(
                        url=data.get('server_url', 'http://localhost:3000'),
                        namespace=data.get('namespace', '/recepciones')
                    ),
                    punto=PuntoConfig(id=int(data.get('punto_id', 1))),
                    printer=PrinterConfig(**printer_data),
                    queue=QueueConfig(
                        max_retries=int(data.get('max_retries', 3)),
                        retry_delay=int(data.get('retry_delay', 2000))
                    ),
                    logging=LoggingConfig(
                        level=data.get('log_level', 'INFO'),
                        file=data.get('log_file', 'print-agent.log')
                    )
                )

                # Generar YAML
                config_dict = config.to_yaml_dict()
                yaml_content = generate_yaml_content(config_dict)

                # Guardar archivo
                CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
                with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
                    f.write(yaml_content)

                self.send_json_response({
                    'success': True,
                    'message': 'Configuracion guardada correctamente',
                    'path': str(CONFIG_PATH)
                })

            except Exception as e:
                self.send_json_response({
                    'success': False,
                    'error': str(e)
                }, 400)

        elif path == '/api/reset':
            # API: Restaurar configuracion por defecto
            try:
                import shutil

                if not DEFAULT_CONFIG_PATH.exists():
                    self.send_json_response({
                        'success': False,
                        'error': 'No se encontro el archivo de configuracion por defecto'
                    }, 404)
                    return

                # Crear backup si existe config actual
                backup_path = None
                if CONFIG_PATH.exists():
                    backup_path = CONFIG_PATH.with_suffix(".yaml.backup")
                    shutil.copy(CONFIG_PATH, backup_path)

                # Copiar default a config
                shutil.copy(DEFAULT_CONFIG_PATH, CONFIG_PATH)

                # Leer y retornar la configuracion restaurada
                import yaml
                with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)

                self.send_json_response({
                    'success': True,
                    'message': 'Configuracion restaurada correctamente',
                    'backup': str(backup_path) if backup_path else None,
                    'config': config
                })

            except Exception as e:
                self.send_json_response({
                    'success': False,
                    'error': str(e)
                }, 500)

        elif path == '/api/shutdown':
            # API: Cerrar servidor
            self.send_json_response({'success': True, 'message': 'Servidor cerrando...'})
            server_should_stop = True

        else:
            self.send_response(404)
            self.end_headers()


class StoppableHTTPServer(HTTPServer):
    """HTTPServer que puede ser detenido"""

    def serve_forever(self):
        global server_should_stop
        while not server_should_stop:
            self.handle_request()


def run_web_server():
    """Inicia el servidor web de configuracion"""
    global http_server, server_should_stop

    server_should_stop = False

    # Encontrar puerto disponible
    port = find_available_port()
    url = f"http://127.0.0.1:{port}"

    print()
    print("=" * 55)
    print("  SIGL Print Agent - Configurador Web")
    print("=" * 55)
    print()
    print(f"  Servidor iniciado en: {url}")
    print()
    print("  Abriendo navegador...")
    print("  (El servidor se cerrara al guardar la configuracion")
    print("   o presione Ctrl+C para cancelar)")
    print()

    # Iniciar servidor
    http_server = StoppableHTTPServer(('127.0.0.1', port), ConfigHandler)

    # Abrir navegador despues de un pequeno delay
    def open_browser():
        import time
        time.sleep(0.5)
        webbrowser.open(url)

    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()

    try:
        http_server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Configuracion cancelada.")
    finally:
        http_server.server_close()
        print("  Servidor cerrado.")


if __name__ == "__main__":
    run_web_server()
