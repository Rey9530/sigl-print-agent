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
            logger=True,
            engineio_logger=True,
        )

        # Registrar handlers de eventos
        self._setup_handlers()

    def _setup_handlers(self):
        """Configura los manejadores de eventos Socket.IO"""
        print(f"[DEBUG] Configurando handlers para namespace: {self.namespace}")
        print(f"[DEBUG] Punto ID: {self.punto_id}")

        # Definir handlers como métodos del closure con referencia a self
        def on_connect():
            print("=" * 50)
            print(">>> CONECTADO AL SERVIDOR WEBSOCKET <<<")
            print(f">>> Namespace: {self.namespace}")
            print(f">>> Escuchando: punto:{self.punto_id}:imprimir-etiqueta")
            print("=" * 50)
            self.connected = True

        def on_disconnect():
            print(">>> DESCONECTADO DEL SERVIDOR <<<")
            self.connected = False

        def on_connect_error(data):
            print(f">>> ERROR DE CONEXION: {data} <<<")

        def on_imprimir_etiqueta(data):
            print("=" * 50)
            print(">>> EVENTO DE IMPRESION RECIBIDO! <<<")
            print(f">>> Codigo rastreo: {data.get('codigo_rastreo', 'N/A')}")
            print(f">>> Cliente: {data.get('cliente', 'N/A')}")
            print("=" * 50)
            self._handle_print_label(data)

        def on_catch_all(event, data):
            print(f">>> [CATCH-ALL] Evento: {event} <<<")

        # Registrar handlers usando .on() directamente
        evento_impresion = f"punto:{self.punto_id}:imprimir-etiqueta"

        print(f"[DEBUG] Registrando handler 'connect' en namespace '{self.namespace}'")
        self.sio.on('connect', on_connect, namespace=self.namespace)

        print(f"[DEBUG] Registrando handler 'disconnect' en namespace '{self.namespace}'")
        self.sio.on('disconnect', on_disconnect, namespace=self.namespace)

        print(f"[DEBUG] Registrando handler 'connect_error' en namespace '{self.namespace}'")
        self.sio.on('connect_error', on_connect_error, namespace=self.namespace)

        print(f"[DEBUG] Registrando handler '{evento_impresion}' en namespace '{self.namespace}'")
        self.sio.on(evento_impresion, on_imprimir_etiqueta, namespace=self.namespace)

        print(f"[DEBUG] Registrando handler '*' (catch-all) en namespace '{self.namespace}'")
        self.sio.on('*', on_catch_all, namespace=self.namespace)

        # Verificar que los handlers se registraron
        print(f"[DEBUG] Handlers en el cliente: {self.sio.handlers}")
        print("[DEBUG] Setup de handlers completado")

    def _handle_print_label(self, data: dict):
        """Procesa un evento de impresion de etiqueta"""
        print(f"[DEBUG] _handle_print_label llamado con: {data.get('codigo_rastreo')}")
        try:
            # Validar datos minimos
            if not data.get("codigo_rastreo"):
                print("[DEBUG] ERROR: Sin codigo_rastreo, ignorando")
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

            print(f"[DEBUG] Agregando trabajo a la cola: {print_job}")
            # Agregar a la cola de impresion
            self.print_queue.add_job(print_job)
            print(f"[DEBUG] Trabajo agregado exitosamente")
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
