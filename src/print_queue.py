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
            return

        self._running = True
        self._worker_thread = threading.Thread(target=self._process_queue, daemon=True)
        self._worker_thread.start()
        logger.info("Cola de impresion iniciada")

    def stop(self):
        """Detiene el procesamiento de la cola"""
        self._running = False
        if self._worker_thread:
            self._worker_thread.join(timeout=5)
        logger.info("Cola de impresion detenida")

    def add_job(self, job_data: dict):
        """Agrega un trabajo a la cola"""
        job = PrintJob.from_dict(job_data)
        self._queue.put(job)
        self._stats["total_jobs"] += 1
        logger.debug(f"Trabajo agregado: {job.codigo_rastreo}")

    def _process_queue(self):
        """Procesa trabajos de la cola en un loop"""
        while self._running:
            try:
                # Obtener trabajo con timeout para poder verificar _running
                try:
                    job = self._queue.get(timeout=1)
                except queue.Empty:
                    continue

                # Procesar el trabajo
                success = self._process_job(job)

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
        try:
            # Formatear la etiqueta
            label_data = self.formatter.format_label(
                codigo_rastreo=job.codigo_rastreo,
                cliente=job.cliente,
                telefono=job.telefono,
                destino=job.destino,
                vendedor=job.vendedor,
                punto_nombre=job.punto_nombre,
                fecha=job.fecha,
            )

            # Si no hay impresora, simular impresion
            if self.printer is None:
                logger.info("=== SIMULACION DE IMPRESION ===")
                for line in label_data.get("text_lines", []):
                    logger.info(line)
                logger.info("=== FIN SIMULACION ===")
                return True

            # Imprimir
            self.printer.print_label(label_data)
            return True

        except Exception as e:
            logger.error(f"Error al procesar trabajo de impresion: {e}")
            return False

    def get_stats(self) -> dict:
        """Retorna estadisticas de la cola"""
        return {
            **self._stats,
            "pending": self._queue.qsize(),
        }
