"""
Schemas Pydantic para validación de datos de entrada/salida.
Incluye payloads de WhatsApp, respuestas de API y DTOs internos.
"""
from datetime import datetime
from typing import Optional, List
from uuid import UUID
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field


# ==============================================================================
# ENUMS PARA SCHEMAS
# ==============================================================================

class EstadoEmbudoEnum(str, Enum):
    FRIO = "frio"
    CALIFICADO = "calificado"
    CITA_AGENDADA = "cita_agendada"
    GANADO = "ganado"
    PERDIDO_LIMPIO = "perdido_limpio"


class TipoLicenciaEnum(str, Enum):
    A2 = "A2"
    B1 = "B1"
    C1 = "C1"
    NO_SABE = "No sabe"


class EmisorEnum(str, Enum):
    CLIENTE = "cliente"
    IA = "ia"
    HUMANO = "humano"


class EstadoCitaEnum(str, Enum):
    AGENDADA = "agendada"
    EN_SITIO = "en_sitio"
    MATRICULADO = "matriculado"
    NO_ASISTIO = "no_asistio"


# ==============================================================================
# SCHEMAS WHATSAPP WEBHOOK (Payload de Meta)
# ==============================================================================

class WhatsAppProfile(BaseModel):
    """Perfil del usuario de WhatsApp."""
    name: str


class WhatsAppContact(BaseModel):
    """Contacto que envía el mensaje."""
    profile: WhatsAppProfile
    wa_id: str  # Número de teléfono


class WhatsAppTextMessage(BaseModel):
    """Contenido del mensaje de texto."""
    body: str


class WhatsAppMessage(BaseModel):
    """Mensaje individual de WhatsApp."""
    from_: str = Field(..., alias="from")  # Número del remitente
    id: str  # wam_id - ID único del mensaje en Meta
    timestamp: str
    type: str  # "text", "image", "audio", etc.
    text: Optional[WhatsAppTextMessage] = None

    class Config:
        populate_by_name = True


class WhatsAppMetadata(BaseModel):
    """Metadata del número de WhatsApp Business."""
    display_phone_number: str
    phone_number_id: str


class WhatsAppValue(BaseModel):
    """Valor del cambio en el webhook."""
    messaging_product: str
    metadata: WhatsAppMetadata
    contacts: Optional[List[WhatsAppContact]] = None
    messages: Optional[List[WhatsAppMessage]] = None


class WhatsAppChange(BaseModel):
    """Cambio notificado por el webhook."""
    value: WhatsAppValue
    field: str


class WhatsAppEntry(BaseModel):
    """Entrada del webhook de WhatsApp."""
    id: str
    changes: List[WhatsAppChange]


class WhatsAppWebhookPayload(BaseModel):
    """
    Payload completo del webhook de WhatsApp.
    Este es el payload que Meta envía cuando llega un mensaje.
    """
    object: str
    entry: List[WhatsAppEntry]

    def get_message(self) -> Optional[WhatsAppMessage]:
        """Extrae el primer mensaje del payload."""
        try:
            return self.entry[0].changes[0].value.messages[0]
        except (IndexError, TypeError):
            return None

    def get_phone_number(self) -> Optional[str]:
        """Extrae el número de teléfono del remitente."""
        message = self.get_message()
        return message.from_ if message else None

    def get_contact_name(self) -> Optional[str]:
        """Extrae el nombre del contacto."""
        try:
            return self.entry[0].changes[0].value.contacts[0].profile.name
        except (IndexError, TypeError):
            return None

    def get_text(self) -> Optional[str]:
        """Extrae el texto del mensaje."""
        message = self.get_message()
        if message and message.text:
            return message.text.body
        return None


# ==============================================================================
# SCHEMAS DE CLIENTE (CRM)
# ==============================================================================

class ClienteBase(BaseModel):
    """Campos base de un cliente."""
    telefono_whatsapp: str = Field(..., min_length=10, max_length=20)
    nombre_cliente: Optional[str] = Field(None, max_length=100)
    tipo_licencia_interes: Optional[TipoLicenciaEnum] = None
    experiencia_previa: Optional[str] = Field(None, max_length=50)


class ClienteCreate(ClienteBase):
    """Schema para crear un cliente."""
    pass


class ClienteUpdate(BaseModel):
    """Schema para actualizar un cliente (todos los campos opcionales)."""
    nombre_cliente: Optional[str] = Field(None, max_length=100)
    tipo_licencia_interes: Optional[TipoLicenciaEnum] = None
    experiencia_previa: Optional[str] = Field(None, max_length=50)
    estado_embudo: Optional[EstadoEmbudoEnum] = None
    opt_in: Optional[bool] = None


class ClienteResponse(ClienteBase):
    """Schema de respuesta con datos del cliente."""
    id: UUID
    estado_embudo: EstadoEmbudoEnum
    opt_in: bool
    fecha_creacion: datetime
    fecha_ultima_interaccion: datetime

    class Config:
        from_attributes = True


# ==============================================================================
# SCHEMAS DE MENSAJES
# ==============================================================================

class MensajeBase(BaseModel):
    """Campos base de un mensaje."""
    contenido: str = Field(..., min_length=1)
    emisor: EmisorEnum


class MensajeCreate(MensajeBase):
    """Schema para crear un mensaje."""
    cliente_id: UUID
    wam_id: Optional[str] = None


class MensajeResponse(MensajeBase):
    """Schema de respuesta con datos del mensaje."""
    id: UUID
    cliente_id: UUID
    wam_id: Optional[str]
    fecha_hora: datetime

    class Config:
        from_attributes = True


class HistorialConversacion(BaseModel):
    """Historial de conversación para enviar a OpenAI."""
    role: str  # "user" o "assistant"
    content: str


# ==============================================================================
# SCHEMAS DE CITAS
# ==============================================================================

class CitaBase(BaseModel):
    """Campos base de una cita."""
    fecha_hora_cita: datetime


class CitaCreate(CitaBase):
    """Schema para crear una cita."""
    cliente_id: UUID


class CitaResponse(CitaBase):
    """Schema de respuesta con datos de la cita."""
    id: UUID
    cliente_id: UUID
    estado: EstadoCitaEnum
    recordatorio_enviado: bool
    fecha_creacion: datetime

    class Config:
        from_attributes = True


# ==============================================================================
# SCHEMAS DE CATÁLOGO
# ==============================================================================

class ServicioBase(BaseModel):
    """Campos base de un servicio."""
    nombre_curso: str = Field(..., max_length=150)
    descripcion_corta: Optional[str] = Field(None, max_length=255)
    precio: Decimal = Field(..., gt=0)
    activo: bool = True


class ServicioResponse(ServicioBase):
    """Schema de respuesta con datos del servicio."""
    id: int

    class Config:
        from_attributes = True


# ==============================================================================
# SCHEMAS DE RESPUESTAS API
# ==============================================================================

class WebhookVerification(BaseModel):
    """Respuesta para verificación del webhook de Meta."""
    hub_mode: str = Field(..., alias="hub.mode")
    hub_verify_token: str = Field(..., alias="hub.verify_token")
    hub_challenge: str = Field(..., alias="hub.challenge")

    class Config:
        populate_by_name = True


class RespuestaIA(BaseModel):
    """Respuesta generada por la IA."""
    mensaje: str
    accion_detectada: Optional[str] = None  # "agendar_cita", "escalar_humano", etc.
    datos_extraidos: Optional[dict] = None  # Datos del cliente extraídos


class StatusResponse(BaseModel):
    """Respuesta genérica de estado."""
    status: str
    message: str
    data: Optional[dict] = None
