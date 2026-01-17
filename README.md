# SIGL Print Agent

Agente de impresion automatica de etiquetas para el sistema logistico de encomiendas SIGL. Se conecta al servidor backend via WebSocket/Socket.IO y recibe eventos para imprimir etiquetas de envio en impresoras termicas ESC/POS o Zebra.

## Caracteristicas

- **Reconexion automatica WebSocket** - Reconexion inteligente con backoff exponencial (1-30 segundos)
- **Cola de impresion con reintentos** - Reintentos automaticos configurables al fallar una impresion
- **Soporte ESC/POS y Zebra** - Compatible con impresoras termicas ESC/POS y Zebra (ZPL)
- **Multiples tipos de conexion** - USB, Serial (COM/ttyUSB) y Network (TCP/IP)
- **Modo simulacion** - Ejecuta sin impresora real para pruebas y desarrollo
- **Logging configurable** - Niveles DEBUG, INFO, WARNING, ERROR con salida a archivo

## Requisitos

- **Python 3.8+**
- **Dependencias** (instaladas automaticamente):
  - `python-socketio[client]` - Cliente Socket.IO
  - `python-escpos` - Soporte impresoras ESC/POS
  - `PyYAML` - Parser de configuracion
  - `pillow` - Procesamiento de imagenes para codigos de barras
  - `pyserial` - Comunicacion serial (opcional)

### Permisos en Linux

Para acceder a impresoras USB/Serial, agregue su usuario a los grupos necesarios:

```bash
sudo usermod -a -G lp $USER
sudo usermod -a -G dialout $USER
```

Luego cierre sesion y vuelva a iniciar.

## Instalacion

### Linux/macOS

```bash
# Clonar o copiar el proyecto
cd print-agent

# Ejecutar instalador
chmod +x install.sh
./install.sh
```

### Windows

```batch
# Abrir CMD o PowerShell en el directorio
cd print-agent

# Ejecutar instalador
install.bat
```

El instalador:
1. Verifica que Python 3.8+ este instalado
2. Crea un entorno virtual (`venv`)
3. Instala las dependencias desde `requirements.txt`
4. Muestra instrucciones para configurar permisos (Linux)

## Configuracion

Edite el archivo `config/config.yaml` con la configuracion de su entorno:

```yaml
# Configuracion del Print Agent para SIGL Encomiendas

server:
  # URL del servidor backend
  url: "http://localhost:3000"
  # Namespace del WebSocket
  namespace: "/recepciones"

punto:
  # ID del punto de servicio (debe coincidir con la BD)
  id: 1

printer:
  # Tipo de impresora: escpos | zebra
  type: "escpos"
  # Tipo de conexion: usb | serial | network
  connection: "usb"

  # Configuracion USB
  usb:
    vendor_id: 0x04b8   # Epson
    product_id: 0x0202  # TM-T88

  # Configuracion serial
  serial:
    port: "COM1"        # Windows: COM1, Linux: /dev/ttyUSB0
    baudrate: 9600

  # Configuracion de red
  network:
    host: "192.168.1.100"
    port: 9100

queue:
  # Numero maximo de reintentos al fallar impresion
  max_retries: 3
  # Delay entre reintentos en milisegundos
  retry_delay: 2000

logging:
  # Nivel: DEBUG | INFO | WARNING | ERROR
  level: "INFO"
  # Archivo de log (opcional)
  file: "print-agent.log"
```

### Ejemplos de Configuracion

#### Impresora USB ESC/POS (Epson TM-T88)

```yaml
printer:
  type: "escpos"
  connection: "usb"
  usb:
    vendor_id: 0x04b8
    product_id: 0x0202
```

Para encontrar Vendor ID y Product ID:
- **Windows**: Device Manager > Impresora > Properties > Details > Hardware IDs
- **Linux**: Ejecutar `lsusb`

#### Impresora Serial

```yaml
printer:
  type: "escpos"
  connection: "serial"
  serial:
    port: "COM3"           # Windows
    # port: "/dev/ttyUSB0" # Linux
    baudrate: 9600
```

#### Impresora de Red

```yaml
printer:
  type: "escpos"
  connection: "network"
  network:
    host: "192.168.1.100"
    port: 9100
```

#### Impresora Zebra (ZPL)

```yaml
printer:
  type: "zebra"
  connection: "network"
  network:
    host: "192.168.1.50"
    port: 9100
```

## Uso

### Ejecutar el Agente

**Linux/macOS:**
```bash
./run.sh
```

**Windows:**
```batch
run.bat
```

### Salida Esperada

```
==================================================
  SIGL Print Agent
  Sistema de Impresion Automatica de Etiquetas
==================================================

2024-01-15 10:30:00 - PrintAgent - INFO - Configuracion cargada correctamente
2024-01-15 10:30:00 - PrintAgent - INFO - Servidor: http://localhost:3000
2024-01-15 10:30:00 - PrintAgent - INFO - Punto de servicio ID: 1
2024-01-15 10:30:00 - PrintAgent - INFO - Tipo de impresora: escpos
2024-01-15 10:30:00 - PrintAgent - INFO - Conexion: usb
2024-01-15 10:30:00 - PrintAgent - INFO - Impresora inicializada correctamente
2024-01-15 10:30:00 - PrintQueue - INFO - Cola de impresion iniciada
2024-01-15 10:30:00 - PrintAgent - INFO - Conectando al servidor WebSocket...
2024-01-15 10:30:01 - WebSocketClient - INFO - Conectado al servidor WebSocket
2024-01-15 10:30:01 - WebSocketClient - INFO - Escuchando eventos para punto:1:imprimir-etiqueta
```

### Evento WebSocket Esperado

El agente escucha eventos en el canal `punto:{id}:imprimir-etiqueta` con el siguiente formato:

```json
{
  "codigo_rastreo": "SIGL-2024-000123",
  "cliente": "Juan Perez",
  "telefono": "0991234567",
  "destino": "Guayaquil - Centro",
  "vendedor": "Maria Lopez",
  "punto_nombre": "Agencia Quito Norte",
  "fecha": "2024-01-15T10:30:00Z"
}
```

## Estructura del Proyecto

```
print-agent/
├── config/
│   └── config.yaml          # Configuracion del agente
├── src/
│   ├── main.py              # Punto de entrada principal
│   ├── websocket_client.py  # Cliente Socket.IO
│   ├── print_queue.py       # Cola de impresion con reintentos
│   ├── label_formatter.py   # Formateador de etiquetas
│   └── printers/
│       ├── __init__.py      # Factory de impresoras
│       ├── base_printer.py  # Clase base abstracta
│       ├── escpos_printer.py # Implementacion ESC/POS
│       └── zebra_printer.py  # Implementacion Zebra ZPL
├── requirements.txt         # Dependencias Python
├── install.sh               # Instalador Linux/macOS
├── install.bat              # Instalador Windows
├── run.sh                   # Ejecutor Linux/macOS
├── run.bat                  # Ejecutor Windows
└── README.md                # Este archivo
```

## Arquitectura

```
┌─────────────────────────────────────────────────────────────────┐
│                        Backend SIGL                              │
│                  (Node.js + Socket.IO)                          │
└─────────────────────────┬───────────────────────────────────────┘
                          │ WebSocket
                          │ evento: punto:{id}:imprimir-etiqueta
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                     SIGL Print Agent                            │
│  ┌─────────────────┐  ┌─────────────────┐  ┌────────────────┐  │
│  │ WebSocketClient │─▶│   PrintQueue    │─▶│ LabelFormatter │  │
│  │                 │  │                 │  │                │  │
│  │ - Reconexion    │  │ - Cola FIFO     │  │ - Texto        │  │
│  │   automatica    │  │ - Reintentos    │  │ - Codigo barras│  │
│  │ - Manejo de     │  │ - Estadisticas  │  │ - ZPL (Zebra)  │  │
│  │   eventos       │  │                 │  │                │  │
│  └─────────────────┘  └────────┬────────┘  └────────────────┘  │
│                                │                                │
│                                ▼                                │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                      Printers                            │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐  │   │
│  │  │ ESC/POS     │  │ Zebra ZPL   │  │ Simulador       │  │   │
│  │  │ (USB/Serial/│  │ (Network)   │  │ (Sin impresora) │  │   │
│  │  │  Network)   │  │             │  │                 │  │   │
│  │  └─────────────┘  └─────────────┘  └─────────────────┘  │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                          │
                          ▼
                  ┌───────────────┐
                  │  Impresora    │
                  │   Termica     │
                  └───────────────┘
```

### Flujo de Impresion

1. **Backend** emite evento WebSocket con datos de la etiqueta
2. **WebSocketClient** recibe el evento y valida los datos
3. **PrintQueue** encola el trabajo de impresion
4. **LabelFormatter** genera el formato de etiqueta (texto o ZPL)
5. **Printer** envia los comandos a la impresora fisica
6. Si falla, **PrintQueue** reintenta hasta `max_retries` veces

## Formato de Etiqueta

### ESC/POS (Impresora Termica)

```
================================
       SIGL ENCOMIENDAS
     Agencia Quito Norte
--------------------------------

    *** SIGL-2024-000123 ***

Cliente: Juan Perez
Tel: 0991234567
Destino: Guayaquil - Centro
Vendedor: Maria Lopez
--------------------------------
       15/01/2024 10:30
================================

    [||||| CODIGO DE BARRAS |||||]
```

### Zebra ZPL

La etiqueta ZPL esta calibrada para etiquetas de 50x25mm e incluye:
- Logo/titulo SIGL ENCOMIENDAS
- Nombre del punto de servicio
- Codigo de rastreo en texto grande
- Codigo de barras CODE128
- Datos del cliente y destino
- Fecha y hora

## Solucion de Problemas

### Error: "No se encontro el archivo config/config.yaml"

```bash
# Crear el archivo de configuracion
cp config/config.yaml.example config/config.yaml
# Editar con sus valores
nano config/config.yaml  # Linux/Mac
notepad config/config.yaml  # Windows
```

### Error: "Error al inicializar impresora"

El agente continuara en **modo simulacion**. Verifique:

1. **USB**: Vendor ID y Product ID correctos (`lsusb` en Linux)
2. **Permisos**: Usuario en grupos `lp` y `dialout` (Linux)
3. **Conexion**: Cable USB/Serial conectado correctamente
4. **Red**: IP y puerto de la impresora accesibles

### Error: "Error de conexion WebSocket"

1. Verifique que el servidor backend esta ejecutandose
2. Confirme la URL en `config.yaml` (`server.url`)
3. Revise el namespace (`server.namespace`)
4. Verifique conectividad de red al servidor

### La impresion falla repetidamente

1. Revise el archivo de log (`print-agent.log`)
2. Aumente el nivel de logging a `DEBUG` para mas detalles
3. Verifique que la impresora tiene papel
4. Reinicie la impresora y el agente

### No se reciben eventos de impresion

1. Verifique que `punto.id` coincide con la base de datos
2. Confirme que el backend esta emitiendo eventos
3. Use `logging.level: DEBUG` para ver todos los eventos WebSocket
4. Pruebe con un cliente Socket.IO de prueba

### Impresora USB no detectada (Linux)

```bash
# Verificar que la impresora aparece
lsusb

# Agregar regla udev para acceso sin root
sudo nano /etc/udev/rules.d/99-escpos.rules

# Agregar linea (reemplazar VENDOR_ID y PRODUCT_ID):
SUBSYSTEM=="usb", ATTR{idVendor}=="04b8", ATTR{idProduct}=="0202", MODE="0666"

# Recargar reglas
sudo udevadm control --reload-rules
sudo udevadm trigger
```

## Detener el Agente

- **Linux/macOS**: `Ctrl+C` en la terminal
- **Windows**: `Ctrl+C` en CMD/PowerShell

El agente realizara un cierre graceful, esperando que la cola de impresion se vacie.
