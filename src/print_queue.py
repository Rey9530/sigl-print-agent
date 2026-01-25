"""
Cola de impresion con reintentos automaticos
"""

import logging
import queue
import threading
import time
from typing import Optional
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger("PrintQueue")


@dataclass
class PrintJob:
    """Representa un trabajo de impresion"""
    codigo_rastreo: str
    cliente: Optional[str]
    telefono: Optional[str]
    destino: Optional[str]
    vendedor: Optional[str]
    punto_nombre: Optional[str]
    fecha: Optional[str]
    retries: int = 0
    created_at: datetime = field(default_factory=datetime.now)

    @classmethod
    def from_dict(cls, data: dict) -> "PrintJob":
        return cls(
            codigo_rastreo=data.get("codigo_rastreo", ""),
            cliente=data.get("cliente"),
            telefono=data.get("telefono"),
            destino=data.get("destino"),
            vendedor=data.get("vendedor"),
            punto_nombre=data.get("punto_nombre"),
            fecha=data.get("fecha"),
        )


class PrintQueue:
    """Cola de impresion con procesamiento en hilo separado"""

    def __init__(
        self,
        printer,
        formatter,
        max_retries: int = 3,
        retry_delay: float = 2.0,
    ):
        self.printer = printer
        self.formatter = formatter
        self.max_retries = max_retries
        self.retry_delay = retry_delay

        self._queue = queue.Queue()
        self._running = False
        self._worker_thread = None
        self._stats = {
            "total_jobs": 0,
            "successful": 0,
            "failed": 0,
        }

    def start(self):
        """Inicia el procesamiento de la cola"""
        if self._running:
            print("[QUEUE] Ya estaba corriendo")
            return

        self._running = True
        self._worker_thread = threading.Thread(target=self._process_queue, daemon=True)
        self._worker_thread.start()
        print("[QUEUE] Cola de impresion iniciada - Worker thread arrancado")

    def stop(self):
        """Detiene el procesamiento de la cola"""
        self._running = False
        if self._worker_thread:
            self._worker_thread.join(timeout=5)
        logger.info("Cola de impresion detenida")

    def add_job(self, job_data: dict):
        """Agrega un trabajo a la cola"""
        print(f"[QUEUE] add_job recibido: {job_data.get('codigo_rastreo')}")
        job = PrintJob.from_dict(job_data)
        self._queue.put(job)
        self._stats["total_jobs"] += 1
        print(f"[QUEUE] Trabajo en cola. Total: {self._stats['total_jobs']}, Pendientes: {self._queue.qsize()}")

    def _process_queue(self):
        """Procesa trabajos de la cola en un loop"""
        print("[QUEUE] Worker thread iniciado")
        while self._running:
            try:
                # Obtener trabajo con timeout para poder verificar _running
                try:
                    job = self._queue.get(timeout=1)
                except queue.Empty:
                    continue

                print(f"[QUEUE] Procesando trabajo: {job.codigo_rastreo}")
                # Procesar el trabajo
                success = self._process_job(job)
                print(f"[QUEUE] Resultado: {'EXITO' if success else 'FALLO'}")

                if success:
                    self._stats["successful"] += 1
                    logger.info(f"Etiqueta impresa exitosamente: {job.codigo_rastreo}")
                else:
                    # Reintentar si no se ha excedido el maximo
                    if job.retries < self.max_retries:
                        job.retries += 1
                        logger.warning(
                            f"Reintentando impresion ({job.retries}/{self.max_retries}): "
                            f"{job.codigo_rastreo}"
                        )
                        time.sleep(self.retry_delay)
                        self._queue.put(job)
                    else:
                        self._stats["failed"] += 1
                        logger.error(
                            f"Fallo definitivo al imprimir etiqueta: {job.codigo_rastreo}"
                        )

                self._queue.task_done()

            except Exception as e:
                logger.error(f"Error en proceso de cola: {e}")

    def _process_job(self, job: PrintJob) -> bool:
        """Procesa un trabajo individual de impresion"""
        print(f"[QUEUE] _process_job: {job.codigo_rastreo}")
        try:
            # Formatear la etiqueta
            print("[QUEUE] Formateando etiqueta...")
            label_data = self.formatter.format_label(
                codigo_rastreo=job.codigo_rastreo,
                cliente=job.cliente,
                telefono=job.telefono,
                destino=job.destino,
                vendedor=job.vendedor,
                punto_nombre=job.punto_nombre,
                fecha=job.fecha,
            )
            print(f"[QUEUE] Etiqueta formateada: {label_data}")

            # Si no hay impresora, simular impresion
            if self.printer is None:
                print("=== SIMULACION DE IMPRESION (sin impresora) ===")
                for line in label_data.get("text_lines", []):
                    print(f"  {line}")
                print("=== FIN SIMULACION ===")
                return True

            # Imprimir
            print(f"[QUEUE] Enviando a impresora: {type(self.printer)}")
            self.printer.print_label(label_data)
            print("[QUEUE] Impresion enviada exitosamente")
            return True

        except Exception as e:
            print(f"[QUEUE] ERROR en _process_job: {e}")
            import traceback
            traceback.print_exc()
            return False

    def get_stats(self) -> dict:
        """Retorna estadisticas de la cola"""
        return {
            **self._stats,
            "pending": self._queue.qsize(),
        }
