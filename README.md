# SIGL Print Agent

Agente de impresion automatica de etiquetas para el sistema logistico de encomiendas SIGL. Se conecta al servidor backend via WebSocket/Socket.IO y recibe eventos para imprimir etiquetas de envio en impresoras termicas ESC/POS o Zebra.

## Caracteristicas

- **Reconexion automatica WebSocket** - Reconexion inteligente con backoff exponencial (1-30 segundos)
- **Cola de impresion con reintentos** - Reintentos automaticos configurables al fallar una impresion
- **Soporte ESC/POS y Zebra** - Compatible con impresoras termicas ESC/POS y Zebra (ZPL)
- **Multiples tipos de conexion** - USB, Serial (COM/ttyUSB) y Network (TCP/IP)
- **Modo simulacion** - Ejecuta sin impresora real para pruebas y desarrollo
- **Logging configurable** - Niveles DEBUG, INFO, WARNING, ERROR con salida a archivo
- **Configurador visual** - Interfaz web y CLI para configuracion facil
- **Deteccion automatica** - Busqueda automatica de impresoras USB y puertos seriales
- **Restaurar configuracion** - Opcion para volver a valores por defecto con backup automatico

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

# Opcion 1: Setup completo automatico (recomendado)
setup-and-run.bat

# Opcion 2: Solo instalar dependencias
install.bat
```

#### Script Unificado: `setup-and-run.bat`

El script `setup-and-run.bat` automatiza todo el proceso de configuracion e inicio:

1. **Verifica/Instala entorno** - Si no existe el entorno virtual, ejecuta `install.bat`
2. **Configuracion** - Si no existe `config/config.yaml`, abre el configurador web automaticamente
3. **Registra autostart** - Configura el agente para iniciar con Windows (Task Scheduler)
4. **Inicia el agente** - Mata cualquier instancia previa y lanza el agente en segundo plano

```
Usuario ejecuta: setup-and-run.bat
         |
         v
  +--------------+
  | Existe venv? |--NO--> Ejecuta install.bat
  +--------------+
         |YES
         v
  +----------------+
  | Existe config? |--NO--> Abre configurador web
  +----------------+        (espera que guarde)
         |YES
         v
  +------------------+
  | Existe autostart?|--NO--> Registra en Task Scheduler
  +------------------+
         |YES
         v
  Mata agente previo (si existe)
         |
         v
  Inicia agente en background
```

#### Instalador Manual: `install.bat`

El instalador:
1. Verifica que Python 3.8+ este instalado
2. Crea un entorno virtual (`venv`)
3. Instala las dependencias desde `requirements.txt`
4. Muestra instrucciones para configurar permisos (Linux)

## Configurador

El agente incluye un configurador visual que facilita la configuracion inicial y modificaciones posteriores.

### Ejecutar el Configurador

**Linux/macOS:**
```bash
./configure.sh
```

**Windows:**
```batch
configure.bat
```

### Modos de Configuracion

Al ejecutar el configurador, se presenta un menu con tres opciones:

```
Seleccione el modo de configuracion:

  1. Interfaz Web (recomendado)
     Abre una pagina web con formulario visual

  2. CLI Interactivo
     Asistente paso a paso en terminal

  3. Restaurar valores por defecto
     Restaura la configuracion original
```

### Interfaz Web

La interfaz web ofrece:
- Formulario visual intuitivo
- Deteccion automatica de impresoras USB
- Deteccion de puertos seriales disponibles
- Prueba de conexion a la impresora
- Opciones avanzadas (reintentos, logging)
- Boton para restaurar valores por defecto

### CLI Interactivo

El asistente CLI guia paso a paso:
1. Configuracion del servidor (URL, namespace)
2. Punto de servicio (ID)
3. Tipo y conexion de impresora
4. Prueba de conexion (opcional)
5. Guardar configuracion

### Opciones de Linea de Comandos

```bash
./configure.sh [opcion]

Opciones:
  --cli, -c    Usar wizard CLI directamente
  --web, -w    Usar interfaz web directamente
  --reset, -r  Restaurar configuracion por defecto
  --help, -h   Mostrar ayuda
```

### Restaurar Configuracion

Si algo falla o desea empezar de cero:

**Desde el menu:**
- Seleccionar opcion 3 en el menu principal

**Desde linea de comandos:**
```bash
./configure.sh --reset
```

**Desde interfaz web:**
- Click en boton "Restaurar Valores por Defecto"

Al restaurar:
- Se crea un backup automatico (`config.yaml.backup`)
- Se restaura desde `config.yaml.default`
- En la web, el formulario se actualiza con los valores restaurados

## Configuracion Manual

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
│   ├── config.yaml          # Configuracion del agente
│   └── config.yaml.default  # Valores por defecto (inmutable)
├── src/
│   ├── main.py              # Punto de entrada principal
│   ├── config_schema.py     # Esquemas de validacion (Pydantic)
│   ├── printer_discovery.py # Deteccion de impresoras
│   ├── websocket_client.py  # Cliente Socket.IO
│   ├── print_queue.py       # Cola de impresion con reintentos
│   ├── label_formatter.py   # Formateador de etiquetas
│   └── printers/
│       ├── __init__.py      # Factory de impresoras
│       ├── base_printer.py  # Clase base abstracta
│       ├── escpos_printer.py # Implementacion ESC/POS
│       └── zebra_printer.py  # Implementacion Zebra ZPL
├── tools/
│   ├── configure.py         # Configurador principal
│   ├── web_config.py        # Servidor web de configuracion
│   └── templates/
│       └── config.html      # Interfaz web del configurador
├── requirements.txt         # Dependencias Python
├── install.sh               # Instalador Linux/macOS
├── install.bat              # Instalador Windows
├── configure.sh             # Configurador Linux/macOS
├── configure.bat            # Configurador Windows
├── run.sh                   # Ejecutor Linux/macOS
├── run.bat                  # Ejecutor Windows
├── run-hidden.vbs           # Ejecutor sin ventana (Windows)
├── setup-and-run.bat        # Setup completo + inicio (Windows)
├── install-autostart.bat    # Instalar inicio automatico (Windows)
├── uninstall-autostart.bat  # Desinstalar inicio automatico (Windows)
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

**Opcion 1 - Usar el configurador (recomendado):**
```bash
./configure.sh      # Linux/Mac
configure.bat       # Windows
```

**Opcion 2 - Restaurar valores por defecto:**
```bash
./configure.sh --reset
```

**Opcion 3 - Copiar manualmente:**
```bash
cp config/config.yaml.default config/config.yaml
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

## Inicio Automatico en Windows

El Print Agent puede configurarse para iniciar automaticamente cuando se enciende la PC, sin necesidad de abrir terminal manualmente.

### Opcion Recomendada: Setup Unificado

Ejecute `setup-and-run.bat` que automaticamente:
- Instala dependencias si es necesario
- Abre el configurador web si no hay configuracion
- Registra el inicio automatico
- Inicia el agente en segundo plano

```batch
setup-and-run.bat
```

### Opcion Manual: Instalar Solo Autostart

Si ya tiene el agente configurado y solo quiere habilitar el inicio automatico:

1. Ejecute `install-autostart.bat` como **Administrador** (clic derecho > "Ejecutar como administrador")
2. Se creara una tarea programada en Windows Task Scheduler
3. El agente iniciara automaticamente al iniciar sesion

```batch
install-autostart.bat
```

### Verificar Instalacion

1. Abra el **Programador de tareas** (Task Scheduler)
   - Presione `Win + R`, escriba `taskschd.msc` y presione Enter
2. Busque la tarea **"SIGL Print Agent"** en la lista
3. Verifique que el estado sea "Listo"

### Desinstalar Autostart

Para desactivar el inicio automatico:

```batch
uninstall-autostart.bat
```

### Notas Importantes

- El agente se ejecuta **sin ventana visible** (en segundo plano)
- Para verificar que esta corriendo:
  - Revise el archivo de log `print-agent.log`
  - Pruebe enviar una impresion desde el sistema
  - Use el Administrador de tareas para ver el proceso Python
- Si necesita detener el agente manualmente:
  - Abra el Administrador de tareas (`Ctrl+Shift+Esc`)
  - Busque el proceso `python.exe` relacionado con el Print Agent
  - Finalice el proceso
