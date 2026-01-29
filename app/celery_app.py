"""
Configuración de Celery para tareas en segundo plano.
"""
import os
from celery import Celery
from celery.schedules import crontab
from dotenv import load_dotenv

load_dotenv()

# Configuración de Redis como broker y backend
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Crear instancia de Celery
celery_app = Celery(
    "bot_conduccion",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.tasks"]  # Importar las tareas
)

# Configuración de Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/Bogota",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutos máximo por tarea
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# Configuración de tareas programadas (Celery Beat)
celery_app.conf.beat_schedule = {
    # Ejecutar cada 5 minutos para revisar seguimientos pendientes
    "ejecutar-seguimientos-pendientes": {
        "task": "app.tasks.ejecutar_seguimientos_pendientes",
        "schedule": crontab(minute="*/5"),  # Cada 5 minutos
    },
    # Ejecutar cada hora para revisar recordatorios de citas
    "enviar-recordatorios-citas": {
        "task": "app.tasks.enviar_recordatorios_citas",
        "schedule": crontab(minute=0),  # Cada hora en punto
    },
}
