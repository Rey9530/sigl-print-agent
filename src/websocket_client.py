"""
Cliente WebSocket para recibir eventos de impresion desde el backend
"""

import logging
import socketio

logger = logging.getLogger("WebSocketClient")


class WebSocketClient:
    """Cliente Socket.IO que escucha eventos de impresion de etiquetas"""

    def __init__(
        self,
        server_url: str,
        namespace: str,
        punto_id: int,
        print_queue,
    ):
        self.server_url = server_url
        self.namespace = namespace
        self.punto_id = punto_id
        self.print_queue = print_queue
        self.connected = False

        # Crear cliente Socket.IO
        self.sio = socketio.Client(
            reconnection=True,
            reconnection_attempts=0,  # Intentos infinitos
            reconnection_delay=1,
            reconnection_delay_max=30,
            logger=False,
            engineio_logger=False,
        )

        # Registrar handlers de eventos
        self._setup_handlers()

    def _setup_handlers(self):
        """Configura los manejadores de eventos Socket.IO"""

        @self.sio.event
        def connect():
            self.connected = True
            logger.info("Conectado al servidor WebSocket")
            logger.info(f"Escuchando eventos para punto:{self.punto_id}:imprimir-etiqueta")

        @self.sio.event
        def disconnect():
            self.connected = False
            logger.warning("Desconectado del servidor WebSocket")

        @self.sio.event
        def connect_error(data):
            logger.error(f"Error de conexion WebSocket: {data}")

        # Evento de impresion de etiqueta para este punto
        evento_impresion = f"punto:{self.punto_id}:imprimir-etiqueta"

        @self.sio.on(evento_impresion)
        def on_imprimir_etiqueta(data):
            logger.info(f"Recibido evento de impresion: {data.get('codigo_rastreo', 'N/A')}")
            self._handle_print_label(data)

        # Tambien escuchar eventos generales (para debugging)
        @self.sio.on("*")
        def catch_all(event, data):
            if event.startswith(f"punto:{self.punto_id}"):
                logger.debug(f"Evento recibido: {event}")

    def _handle_print_label(self, data: dict):
        """Procesa un evento de impresion de etiqueta"""
        try:
            # Validar datos minimos
            if not data.get("codigo_rastreo"):
                logger.error("Evento de impresion sin codigo_rastreo, ignorando")
                return

            # Crear trabajo de impresion
            print_job = {
                "codigo_rastreo": data.get("codigo_rastreo"),
                "cliente": data.get("cliente"),
                "telefono": data.get("telefono"),
                "destino": data.get("destino"),
                "vendedor": data.get("vendedor"),
                "punto_nombre": data.get("punto_nombre"),
                "fecha": data.get("fecha"),
            }

            # Agregar a la cola de impresion
            self.print_queue.add_job(print_job)
            logger.info(f"Trabajo de impresion agregado a la cola: {print_job['codigo_rastreo']}")

        except Exception as e:
            logger.error(f"Error al procesar evento de impresion: {e}")

    def connect(self):
        """Conecta al servidor WebSocket"""
        try:
            url = f"{self.server_url}{self.namespace}"
            logger.info(f"Conectando a {url}")
            self.sio.connect(
                self.server_url,
                namespaces=[self.namespace],
                wait_timeout=10,
            )
            # Bloquear hasta desconexion
            self.sio.wait()
        except socketio.exceptions.ConnectionError as e:
            logger.error(f"Error al conectar al servidor: {e}")
            raise

    def disconnect(self):
        """Desconecta del servidor WebSocket"""
        if self.connected:
            logger.info("Desconectando del servidor WebSocket...")
            self.sio.disconnect()
            self.connected = False

    def is_connected(self) -> bool:
        """Retorna True si esta conectado al servidor"""
        return self.connected
