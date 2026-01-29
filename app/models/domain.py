"""
Modelos de dominio SQLAlchemy para el Bot de Conducción.
Estos modelos mapean directamente a las tablas de PostgreSQL.
"""
import enum
from datetime import datetime
from uuid import uuid4
from decimal import Decimal

from sqlalchemy import (
    Column, String, Text, Boolean, Integer, 
    ForeignKey, DECIMAL, Enum as SQLEnum
)
from sqlalchemy.dialects.postgresql import UUID, TIMESTAMP
from sqlalchemy.orm import relationship

from app.config.database import Base


# ==============================================================================
# ENUMS (Tipos de datos que coinciden con los de PostgreSQL)
# ==============================================================================

class EstadoEmbudo(str, enum.Enum):
    """Estado del cliente en el embudo de ventas."""
    FRIO = "frio"
    CALIFICADO = "calificado"
    CITA_AGENDADA = "cita_agendada"
    GANADO = "ganado"
    PERDIDO_LIMPIO = "perdido_limpio"


class TipoLicencia(str, enum.Enum):
    """Tipo de licencia de interés del cliente."""
    A2 = "A2"
    B1 = "B1"
    C1 = "C1"
    NO_SABE = "No sabe"


class EstadoSesion(str, enum.Enum):
    """Estado de la sesión de WhatsApp (ventana de 24h)."""
    ABIERTA = "abierta"
    CERRADA = "cerrada"


class Emisor(str, enum.Enum):
    """Quién envió el mensaje."""
    CLIENTE = "cliente"
    IA = "ia"
    HUMANO = "humano"


class EstadoCita(str, enum.Enum):
    """Estado de una cita agendada."""
    AGENDADA = "agendada"
    EN_SITIO = "en_sitio"
    MATRICULADO = "matriculado"
    NO_ASISTIO = "no_asistio"


class TipoSeguimiento(str, enum.Enum):
    """Tipo de seguimiento automático (Celery)."""
    TOQUE_SUAVE_3H = "toque_suave_3h"
    GATILLO_ESCASEZ_24H = "gatillo_escasez_24h"
    RECORDATORIO_CITA_1H = "recordatorio_cita_1h"


class EstadoSeguimiento(str, enum.Enum):
    """Estado de un seguimiento programado."""
    PENDIENTE = "pendiente"
    CANCELADO_POR_RESPUESTA = "cancelado_por_respuesta"
    EJECUTADO = "ejecutado"


class MotivoTicket(str, enum.Enum):
    """Motivo de escalación a humano."""
    SOLICITUD_LLAMADA = "solicitud_llamada"
    QUEJA_GRAVE = "queja_grave"
    PREGUNTA_COMPLEJA = "pregunta_compleja"


class EstadoTicket(str, enum.Enum):
    """Estado de un ticket de intervención humana."""
    ABIERTO_URGENTE = "abierto_urgente"
    RESUELTO = "resuelto"


# ==============================================================================
# MODELOS (Tablas de la Base de Datos)
# ==============================================================================

class Cliente(Base):
    """
    Tabla: clientes
    CRM principal con información del cliente y estado en el embudo.
    """
    __tablename__ = "clientes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    telefono_whatsapp = Column(String(20), unique=True, nullable=False, index=True)
    nombre_cliente = Column(String(100), nullable=True)
    tipo_licencia_interes = Column(SQLEnum(TipoLicencia, name="tipo_licencia_enum"), nullable=True)
    experiencia_previa = Column(String(50), nullable=True)
    estado_embudo = Column(
        SQLEnum(EstadoEmbudo, name="estado_embudo_enum"), 
        default=EstadoEmbudo.FRIO
    )
    opt_in = Column(Boolean, default=True)
    fecha_creacion = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)
    fecha_ultima_interaccion = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)

    # Relaciones
    sesiones = relationship("SesionWhatsApp", back_populates="cliente", cascade="all, delete-orphan")
    mensajes = relationship("HistorialMensaje", back_populates="cliente", cascade="all, delete-orphan")
    citas = relationship("AgendamientoCita", back_populates="cliente", cascade="all, delete-orphan")
    seguimientos = relationship("SeguimientoProgramado", back_populates="cliente", cascade="all, delete-orphan")
    tickets = relationship("TicketIntervencionHumana", back_populates="cliente", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Cliente {self.telefono_whatsapp} - {self.nombre_cliente}>"


class SesionWhatsApp(Base):
    """
    Tabla: sesiones_whatsapp
    Control de la ventana de 24 horas de WhatsApp Business API.
    """
    __tablename__ = "sesiones_whatsapp"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    cliente_id = Column(UUID(as_uuid=True), ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False)
    fecha_inicio = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)
    fecha_vencimiento_24h = Column(TIMESTAMP(timezone=True), nullable=False)
    estado = Column(SQLEnum(EstadoSesion, name="estado_sesion_enum"), default=EstadoSesion.ABIERTA)

    # Relaciones
    cliente = relationship("Cliente", back_populates="sesiones")

    def __repr__(self):
        return f"<SesionWhatsApp {self.id} - {self.estado}>"


class HistorialMensaje(Base):
    """
    Tabla: historial_mensajes
    Memoria conversacional de la IA - Todos los mensajes intercambiados.
    """
    __tablename__ = "historial_mensajes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    cliente_id = Column(UUID(as_uuid=True), ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False)
    wam_id = Column(String(100), unique=True, nullable=True)  # ID oficial de Meta
    emisor = Column(SQLEnum(Emisor, name="emisor_enum"), nullable=False)
    contenido = Column(Text, nullable=False)
    fecha_hora = Column(TIMESTAMP(timezone=True), default=datetime.utcnow, index=True)

    # Relaciones
    cliente = relationship("Cliente", back_populates="mensajes")

    def __repr__(self):
        return f"<Mensaje {self.emisor} - {self.contenido[:30]}...>"


class ConfiguracionPrompt(Base):
    """
    Tabla: configuracion_prompts
    El cerebro de la IA - Prompts dinámicos configurables.
    """
    __tablename__ = "configuracion_prompts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nombre_prompt = Column(String(50), unique=True, nullable=False)
    texto_prompt = Column(Text, nullable=False)
    activo = Column(Boolean, default=True)

    def __repr__(self):
        return f"<Prompt {self.nombre_prompt}>"


class AgendamientoCita(Base):
    """
    Tabla: agendamiento_citas
    Registro de citas agendadas (espejo para Google Sheets).
    """
    __tablename__ = "agendamiento_citas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    cliente_id = Column(UUID(as_uuid=True), ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False)
    fecha_hora_cita = Column(TIMESTAMP(timezone=True), nullable=False, index=True)
    estado = Column(SQLEnum(EstadoCita, name="estado_cita_enum"), default=EstadoCita.AGENDADA)
    recordatorio_enviado = Column(Boolean, default=False)
    fecha_creacion = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)

    # Relaciones
    cliente = relationship("Cliente", back_populates="citas")

    def __repr__(self):
        return f"<Cita {self.fecha_hora_cita} - {self.estado}>"


class SeguimientoProgramado(Base):
    """
    Tabla: seguimientos_programados
    Tareas automáticas de Celery (retargeting, recordatorios).
    """
    __tablename__ = "seguimientos_programados"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    cliente_id = Column(UUID(as_uuid=True), ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False)
    tipo_seguimiento = Column(SQLEnum(TipoSeguimiento, name="tipo_seguimiento_enum"), nullable=False)
    fecha_ejecucion = Column(TIMESTAMP(timezone=True), nullable=False, index=True)
    estado = Column(
        SQLEnum(EstadoSeguimiento, name="estado_seguimiento_enum"), 
        default=EstadoSeguimiento.PENDIENTE
    )
    fecha_creacion = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)

    # Relaciones
    cliente = relationship("Cliente", back_populates="seguimientos")

    def __repr__(self):
        return f"<Seguimiento {self.tipo_seguimiento} - {self.estado}>"


class TicketIntervencionHumana(Base):
    """
    Tabla: tickets_intervencion_humana
    Puente telefónico - Casos escalados a un humano.
    """
    __tablename__ = "tickets_intervencion_humana"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    cliente_id = Column(UUID(as_uuid=True), ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False)
    motivo = Column(SQLEnum(MotivoTicket, name="motivo_ticket_enum"), nullable=False)
    estado = Column(SQLEnum(EstadoTicket, name="estado_ticket_enum"), default=EstadoTicket.ABIERTO_URGENTE)
    notas_admin = Column(Text, nullable=True)
    fecha_apertura = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)

    # Relaciones
    cliente = relationship("Cliente", back_populates="tickets")

    def __repr__(self):
        return f"<Ticket {self.motivo} - {self.estado}>"


class CatalogoServicio(Base):
    """
    Tabla: catalogo_servicios
    Precios y cursos disponibles (fuente de verdad para la IA).
    """
    __tablename__ = "catalogo_servicios"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nombre_curso = Column(String(150), nullable=False)
    descripcion_corta = Column(String(255), nullable=True)
    precio = Column(DECIMAL(10, 2), nullable=False)
    activo = Column(Boolean, default=True)

    def __repr__(self):
        return f"<Servicio {self.nombre_curso} - ${self.precio}>"
