"""
Módulo de schemas Pydantic del Bot de Conducción.
"""
from .payloads import (
    # Enums
    EstadoEmbudoEnum,
    TipoLicenciaEnum,
    EmisorEnum,
    EstadoCitaEnum,
    # WhatsApp Webhook
    WhatsAppWebhookPayload,
    WhatsAppMessage,
    WhatsAppContact,
    WebhookVerification,
    # Cliente
    ClienteBase,
    ClienteCreate,
    ClienteUpdate,
    ClienteResponse,
    # Mensajes
    MensajeBase,
    MensajeCreate,
    MensajeResponse,
    HistorialConversacion,
    # Citas
    CitaBase,
    CitaCreate,
    CitaResponse,
    # Catálogo
    ServicioBase,
    ServicioResponse,
    # Respuestas
    RespuestaIA,
    StatusResponse,
)

__all__ = [
    # Enums
    "EstadoEmbudoEnum",
    "TipoLicenciaEnum",
    "EmisorEnum",
    "EstadoCitaEnum",
    # WhatsApp
    "WhatsAppWebhookPayload",
    "WhatsAppMessage",
    "WhatsAppContact",
    "WebhookVerification",
    # Cliente
    "ClienteBase",
    "ClienteCreate",
    "ClienteUpdate",
    "ClienteResponse",
    # Mensajes
    "MensajeBase",
    "MensajeCreate",
    "MensajeResponse",
    "HistorialConversacion",
    # Citas
    "CitaBase",
    "CitaCreate",
    "CitaResponse",
    # Catálogo
    "ServicioBase",
    "ServicioResponse",
    # Respuestas
    "RespuestaIA",
    "StatusResponse",
]
