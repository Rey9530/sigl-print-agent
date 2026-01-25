"""
Esquema de validacion para la configuracion del Print Agent
Usa Pydantic para validacion estricta de tipos y valores
"""

from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Literal, Optional


class ServerConfig(BaseModel):
    """Configuracion del servidor backend"""
    url: str = Field(default="http://localhost:3000", description="URL del servidor backend")
    namespace: str = Field(default="/recepciones", description="Namespace del WebSocket")

    @field_validator('url')
    @classmethod
    def validate_url(cls, v: str) -> str:
        if not v.startswith(('http://', 'https://')):
            raise ValueError('URL debe comenzar con http:// o https://')
        return v.rstrip('/')

    @field_validator('namespace')
    @classmethod
    def validate_namespace(cls, v: str) -> str:
        if not v.startswith('/'):
            return '/' + v
        return v


class PuntoConfig(BaseModel):
    """Configuracion del punto de servicio"""
    id: int = Field(ge=1, description="ID del punto de servicio")


class UsbConfig(BaseModel):
    """Configuracion para conexion USB"""
    vendor_id: str | int = Field(description="Vendor ID de la impresora (hex o int)")
    product_id: str | int = Field(description="Product ID de la impresora (hex o int)")

    @field_validator('vendor_id', 'product_id')
    @classmethod
    def parse_hex_or_int(cls, v):
        if isinstance(v, str):
            if v.startswith('0x'):
                return int(v, 16)
            return int(v)
        return v


class SerialConfig(BaseModel):
    """Configuracion para conexion serial"""
    port: str = Field(description="Puerto serial (COM1, COM2, etc)")
    baudrate: int = Field(default=9600, description="Velocidad de baudios")

    @field_validator('baudrate')
    @classmethod
    def validate_baudrate(cls, v: int) -> int:
        valid_baudrates = [1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200]
        if v not in valid_baudrates:
            raise ValueError(f'Baudrate debe ser uno de: {valid_baudrates}')
        return v


class NetworkConfig(BaseModel):
    """Configuracion para conexion de red"""
    host: str = Field(description="Direccion IP o hostname")
    port: int = Field(default=9100, ge=1, le=65535, description="Puerto de impresion")


class WindowsConfig(BaseModel):
    """Configuracion para conexion via Windows spooler"""
    printer_name: str = Field(min_length=1, description="Nombre de la impresora en Windows")


class PrinterConfig(BaseModel):
    """Configuracion de la impresora"""
    type: Literal["escpos", "zebra", "tsc"] = Field(default="escpos", description="Tipo de impresora")
    connection: Literal["usb", "serial", "network", "windows"] = Field(default="usb", description="Tipo de conexion")
    usb: Optional[UsbConfig] = None
    serial: Optional[SerialConfig] = None
    network: Optional[NetworkConfig] = None
    windows: Optional[WindowsConfig] = None

    @model_validator(mode='after')
    def validate_connection_config(self):
        """Valida que la configuracion de conexion exista"""
        if self.connection == 'usb' and self.usb is None:
            raise ValueError('Configuracion USB requerida cuando connection=usb')
        if self.connection == 'serial' and self.serial is None:
            raise ValueError('Configuracion serial requerida cuando connection=serial')
        if self.connection == 'network' and self.network is None:
            raise ValueError('Configuracion network requerida cuando connection=network')
        if self.connection == 'windows' and self.windows is None:
            raise ValueError('Configuracion windows requerida cuando connection=windows')
        return self


class QueueConfig(BaseModel):
    """Configuracion de la cola de impresion"""
    max_retries: int = Field(default=3, ge=0, le=10, description="Numero maximo de reintentos")
    retry_delay: int = Field(default=2000, ge=100, le=60000, description="Delay entre reintentos (ms)")


class LoggingConfig(BaseModel):
    """Configuracion de logging"""
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(default="INFO", description="Nivel de log")
    file: Optional[str] = Field(default="print-agent.log", description="Archivo de log")


class Config(BaseModel):
    """Configuracion completa del Print Agent"""
    server: ServerConfig = Field(default_factory=ServerConfig)
    punto: PuntoConfig
    printer: PrinterConfig
    queue: QueueConfig = Field(default_factory=QueueConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)

    def to_yaml_dict(self) -> dict:
        """Convierte la configuracion a un diccionario listo para YAML"""
        data = self.model_dump()

        # Convertir vendor_id y product_id a formato hex para YAML
        if data['printer'].get('usb'):
            usb = data['printer']['usb']
            usb['vendor_id'] = f"0x{usb['vendor_id']:04x}"
            usb['product_id'] = f"0x{usb['product_id']:04x}"

        # Eliminar configuraciones de conexion no usadas
        connection = data['printer']['connection']
        for conn_type in ['usb', 'serial', 'network', 'windows']:
            if conn_type != connection:
                data['printer'][conn_type] = None

        return data


def validate_config(config_dict: dict) -> Config:
    """Valida un diccionario de configuracion y retorna un objeto Config"""
    return Config(**config_dict)


def create_default_config(
    punto_id: int,
    printer_type: str = "escpos",
    connection: str = "usb",
    **kwargs
) -> Config:
    """Crea una configuracion por defecto con los parametros dados"""
    printer_config = {
        "type": printer_type,
        "connection": connection,
    }

    if connection == "usb":
        printer_config["usb"] = kwargs.get("usb", {"vendor_id": 0x04b8, "product_id": 0x0202})
    elif connection == "serial":
        printer_config["serial"] = kwargs.get("serial", {"port": "COM1", "baudrate": 9600})
    elif connection == "network":
        printer_config["network"] = kwargs.get("network", {"host": "192.168.1.100", "port": 9100})
    elif connection == "windows":
        printer_config["windows"] = kwargs.get("windows", {"printer_name": ""})

    return Config(
        server=ServerConfig(**kwargs.get("server", {})),
        punto=PuntoConfig(id=punto_id),
        printer=PrinterConfig(**printer_config),
        queue=QueueConfig(**kwargs.get("queue", {})),
        logging=LoggingConfig(**kwargs.get("logging", {})),
    )
