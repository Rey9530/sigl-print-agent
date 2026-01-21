#!/usr/bin/env python3
"""
SIGL Print Agent - Herramienta de Configuracion
Permite configurar el agente de impresion via Web o CLI
"""

import sys
import os
from pathlib import Path

# Agregar directorio src al path
BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR / "src"))

import yaml
from config_schema import (
    Config, ServerConfig, PuntoConfig, PrinterConfig,
    UsbConfig, SerialConfig, NetworkConfig, QueueConfig, LoggingConfig,
    validate_config
)
from printer_discovery import discover_all, test_usb_printer, test_serial_port, test_network_printer


CONFIG_PATH = BASE_DIR / "config" / "config.yaml"
DEFAULT_CONFIG_PATH = BASE_DIR / "config" / "config.yaml.default"


def print_header():
    """Imprime el header del configurador"""
    print()
    print("=" * 55)
    print("  SIGL Print Agent - Configurador")
    print("  Sistema de Impresion Automatica de Etiquetas")
    print("=" * 55)
    print()


def reset_config():
    """Restaura la configuracion a valores por defecto"""
    print_header()
    print("Restaurar configuracion a valores por defecto")
    print("-" * 55)
    print()

    if not DEFAULT_CONFIG_PATH.exists():
        print("  Error: No se encontro el archivo de configuracion por defecto.")
        print(f"  Archivo esperado: {DEFAULT_CONFIG_PATH}")
        return False

    # Confirmar con el usuario
    confirm = input("  Esta seguro que desea restaurar la configuracion? (s/N): ").strip().lower()
    if confirm not in ["s", "si", "y", "yes"]:
        print("\n  Operacion cancelada.")
        return False

    try:
        import shutil
        # Crear backup si existe config actual
        if CONFIG_PATH.exists():
            backup_path = CONFIG_PATH.with_suffix(".yaml.backup")
            shutil.copy(CONFIG_PATH, backup_path)
            print(f"\n  Backup creado: {backup_path}")

        # Copiar default a config
        shutil.copy(DEFAULT_CONFIG_PATH, CONFIG_PATH)
        print(f"  Configuracion restaurada exitosamente!")
        print(f"\n  Archivo: {CONFIG_PATH}")
        print()
        print("  Puede ejecutar el configurador nuevamente para personalizar")
        print("  o iniciar el agente con los valores por defecto.")
        print()
        return True

    except Exception as e:
        print(f"\n  Error al restaurar configuracion: {e}")
        return False


def get_input(prompt: str, default: str = None) -> str:
    """Solicita input al usuario con valor por defecto opcional"""
    if default:
        user_input = input(f"{prompt} [{default}]: ").strip()
        return user_input if user_input else default
    return input(f"{prompt}: ").strip()


def get_int_input(prompt: str, default: int = None, min_val: int = None, max_val: int = None) -> int:
    """Solicita input numerico al usuario"""
    while True:
        try:
            if default is not None:
                value = input(f"{prompt} [{default}]: ").strip()
                value = int(value) if value else default
            else:
                value = int(input(f"{prompt}: ").strip())

            if min_val is not None and value < min_val:
                print(f"  Error: Valor debe ser >= {min_val}")
                continue
            if max_val is not None and value > max_val:
                print(f"  Error: Valor debe ser <= {max_val}")
                continue

            return value
        except ValueError:
            print("  Error: Ingrese un numero valido")


def get_choice(prompt: str, options: list[str], default: int = 1) -> int:
    """Solicita seleccion de una lista de opciones"""
    while True:
        try:
            choice = input(f"{prompt} [{default}]: ").strip()
            choice = int(choice) if choice else default

            if 1 <= choice <= len(options):
                return choice

            print(f"  Error: Seleccione entre 1 y {len(options)}")
        except ValueError:
            print("  Error: Ingrese un numero valido")


def run_cli_wizard():
    """Ejecuta el asistente de configuracion CLI"""
    print_header()
    print("Modo: CLI Interactivo")
    print("-" * 55)
    print()

    # === PASO 1: Servidor ===
    print("[1/5] CONFIGURACION DEL SERVIDOR")
    print()
    server_url = get_input("  URL del backend", "http://localhost:3000")
    namespace = get_input("  Namespace WebSocket", "/recepciones")
    print()

    # === PASO 2: Punto de Servicio ===
    print("[2/5] PUNTO DE SERVICIO")
    print()
    punto_id = get_int_input("  ID del punto de servicio", min_val=1)
    print()

    # === PASO 3: Impresora ===
    print("[3/5] CONFIGURACION DE IMPRESORA")
    print()

    # Tipo de impresora
    print("  Tipo de impresora:")
    print("    1. ESC/POS (impresoras termicas estandar)")
    print("    2. Zebra (impresoras ZPL)")
    printer_type_choice = get_choice("  Seleccione", ["escpos", "zebra"], 1)
    printer_type = "escpos" if printer_type_choice == 1 else "zebra"
    print()

    # Tipo de conexion
    print("  Tipo de conexion:")
    print("    1. USB")
    print("    2. Serial (COM/ttyUSB)")
    print("    3. Red (TCP/IP)")
    connection_choice = get_choice("  Seleccione", ["usb", "serial", "network"], 1)
    connection = ["usb", "serial", "network"][connection_choice - 1]
    print()

    # Configurar segun tipo de conexion
    usb_config = None
    serial_config = None
    network_config = None

    if connection == "usb":
        print("  Buscando impresoras USB...")
        devices = discover_all()
        usb_printers = devices.get("usb", [])

        if usb_printers:
            print()
            print("  Impresoras USB encontradas:")
            for i, p in enumerate(usb_printers, 1):
                print(f"    {i}. {p['display_name']}")
            print(f"    {len(usb_printers) + 1}. Ingresar manualmente")
            print()

            choice = get_choice("  Seleccione", usb_printers + ["manual"], 1)

            if choice <= len(usb_printers):
                selected = usb_printers[choice - 1]
                usb_config = UsbConfig(
                    vendor_id=selected["vendor_id"],
                    product_id=selected["product_id"]
                )
            else:
                # Manual
                vendor_id = get_input("  Vendor ID (hex, ej: 0x04b8)", "0x04b8")
                product_id = get_input("  Product ID (hex, ej: 0x0202)", "0x0202")
                usb_config = UsbConfig(vendor_id=vendor_id, product_id=product_id)
        else:
            print("  No se encontraron impresoras USB.")
            print("  Ingrese los valores manualmente:")
            vendor_id = get_input("  Vendor ID (hex, ej: 0x04b8)", "0x04b8")
            product_id = get_input("  Product ID (hex, ej: 0x0202)", "0x0202")
            usb_config = UsbConfig(vendor_id=vendor_id, product_id=product_id)

    elif connection == "serial":
        print("  Buscando puertos seriales...")
        devices = discover_all()
        serial_ports = devices.get("serial", [])

        if serial_ports:
            print()
            print("  Puertos seriales encontrados:")
            for i, p in enumerate(serial_ports, 1):
                print(f"    {i}. {p['display_name']}")
            print(f"    {len(serial_ports) + 1}. Ingresar manualmente")
            print()

            choice = get_choice("  Seleccione", serial_ports + ["manual"], 1)

            if choice <= len(serial_ports):
                selected = serial_ports[choice - 1]
                port = selected["device"]
            else:
                port = get_input("  Puerto serial", "COM1" if sys.platform == "win32" else "/dev/ttyUSB0")
        else:
            print("  No se encontraron puertos seriales.")
            port = get_input("  Puerto serial", "COM1" if sys.platform == "win32" else "/dev/ttyUSB0")

        print()
        print("  Velocidades de baudios comunes:")
        print("    1. 9600 (mas comun)")
        print("    2. 19200")
        print("    3. 38400")
        print("    4. 115200")
        baudrate_options = [9600, 19200, 38400, 115200]
        baudrate_choice = get_choice("  Seleccione", baudrate_options, 1)
        baudrate = baudrate_options[baudrate_choice - 1]

        serial_config = SerialConfig(port=port, baudrate=baudrate)

    elif connection == "network":
        host = get_input("  Direccion IP de la impresora", "192.168.1.100")
        port = get_int_input("  Puerto", default=9100, min_val=1, max_val=65535)
        network_config = NetworkConfig(host=host, port=port)

    print()

    # === PASO 4: Prueba de Conexion ===
    print("[4/5] PRUEBA DE CONEXION (opcional)")
    print()
    test_conn = get_input("  Probar conexion a impresora? (s/N)", "n").lower()

    if test_conn in ["s", "si", "y", "yes"]:
        print("  Probando conexion...")

        success = False
        if connection == "usb":
            success = test_usb_printer(usb_config.vendor_id, usb_config.product_id)
        elif connection == "serial":
            success = test_serial_port(serial_config.port, serial_config.baudrate)
        elif connection == "network":
            success = test_network_printer(network_config.host, network_config.port)

        if success:
            print("  Conexion exitosa!")
        else:
            print("  No se pudo conectar a la impresora.")
            print("  Verifique que esta conectada y encendida.")
            cont = get_input("  Continuar de todas formas? (s/N)", "n").lower()
            if cont not in ["s", "si", "y", "yes"]:
                print("\n  Configuracion cancelada.")
                return

    print()

    # === PASO 5: Guardar ===
    print("[5/5] GUARDAR CONFIGURACION")
    print()

    # Construir configuracion
    try:
        printer_config = PrinterConfig(
            type=printer_type,
            connection=connection,
            usb=usb_config,
            serial=serial_config,
            network=network_config
        )

        config = Config(
            server=ServerConfig(url=server_url, namespace=namespace),
            punto=PuntoConfig(id=punto_id),
            printer=printer_config,
            queue=QueueConfig(),
            logging=LoggingConfig()
        )

        # Convertir a YAML
        config_dict = config.to_yaml_dict()

        # Agregar comentarios
        yaml_content = generate_yaml_with_comments(config_dict)

        # Guardar
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            f.write(yaml_content)

        print(f"  Configuracion guardada en: {CONFIG_PATH}")
        print()
        print("  Para iniciar el agente, ejecute:")
        print("    ./run.sh (Linux/Mac)")
        print("    run.bat (Windows)")
        print()

    except Exception as e:
        print(f"  Error al guardar configuracion: {e}")
        return


def generate_yaml_with_comments(config: dict) -> str:
    """Genera el contenido YAML con comentarios explicativos"""
    lines = [
        "# Configuracion del Print Agent para SIGL Encomiendas",
        "# Generado automaticamente por el configurador",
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
        f"  # Tipo de impresora: escpos | zebra",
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


def start_web_config():
    """Inicia el servidor web de configuracion"""
    try:
        from web_config import run_web_server
        run_web_server()
    except ImportError as e:
        print(f"Error: No se pudo cargar el modulo web_config: {e}")
        print("Ejecutando wizard CLI como alternativa...")
        run_cli_wizard()


def main():
    """Punto de entrada principal"""
    print_header()

    # Verificar si hay argumentos de linea de comandos
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg in ["--cli", "-c"]:
            run_cli_wizard()
            return
        elif arg in ["--web", "-w"]:
            start_web_config()
            return
        elif arg in ["--reset", "-r"]:
            reset_config()
            return
        elif arg in ["--help", "-h"]:
            print("Uso: configure.py [opcion]")
            print()
            print("Opciones:")
            print("  --cli, -c    Usar wizard CLI")
            print("  --web, -w    Usar interfaz web")
            print("  --reset, -r  Restaurar configuracion por defecto")
            print("  --help, -h   Mostrar esta ayuda")
            print()
            print("Sin opciones, muestra menu de seleccion.")
            return

    # Menu de seleccion
    print("Seleccione el modo de configuracion:")
    print()
    print("  1. Interfaz Web (recomendado)")
    print("     Abre una pagina web con formulario visual")
    print()
    print("  2. CLI Interactivo")
    print("     Asistente paso a paso en terminal")
    print()
    print("  3. Restaurar valores por defecto")
    print("     Restaura la configuracion original")
    print()

    choice = get_choice("Seleccione", ["web", "cli", "reset"], 1)

    if choice == 1:
        start_web_config()
    elif choice == 2:
        run_cli_wizard()
    else:
        reset_config()


if __name__ == "__main__":
    main()
