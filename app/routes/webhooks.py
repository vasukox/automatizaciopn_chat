"""
Rutas de Webhooks - Endpoints para WhatsApp Business API.
Este es el punto de entrada de todos los mensajes de WhatsApp.
"""
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Request, Response, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import get_db
from app.models import (
    Cliente, SesionWhatsApp, HistorialMensaje,
    SeguimientoProgramado, TicketIntervencionHumana,
    Emisor, EstadoSesion, EstadoEmbudo,
    TipoSeguimiento, EstadoSeguimiento, MotivoTicket
)
from app.schemas import WhatsAppWebhookPayload, StatusResponse
from app.services import ai_service, whatsapp_service, gsheets_service


router = APIRouter(prefix="/webhook", tags=["WhatsApp Webhook"])


# ==============================================================================
# VERIFICACIÓN DEL WEBHOOK (GET)
# ==============================================================================

@router.get("")
async def verificar_webhook(
    request: Request,
    hub_mode: Optional[str] = Query(None, alias="hub.mode"),
    hub_verify_token: Optional[str] = Query(None, alias="hub.verify_token"),
    hub_challenge: Optional[str] = Query(None, alias="hub.challenge")
):
    """
    Endpoint de verificación del webhook de Meta.
    Meta envía un GET con hub.mode, hub.verify_token y hub.challenge.
    Debemos responder con el challenge si el token es válido.
    """
    if not hub_mode or not hub_verify_token or not hub_challenge:
        raise HTTPException(status_code=400, detail="Parámetros de verificación faltantes")
    
    challenge = whatsapp_service.verificar_webhook(hub_mode, hub_verify_token, hub_challenge)
    
    if challenge:
        return Response(content=challenge, media_type="text/plain")
    
    raise HTTPException(status_code=403, detail="Token de verificación inválido")


# ==============================================================================
# RECEPCIÓN DE MENSAJES (POST)
# ==============================================================================

@router.post("")
async def recibir_mensaje(
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Endpoint principal que recibe los mensajes de WhatsApp.
    
    Flujo:
    1. Parsear el payload de Meta
    2. Obtener o crear el cliente
    3. Gestionar la sesión de 24h
    4. Guardar el mensaje entrante
    5. Generar respuesta con IA
    6. Enviar respuesta por WhatsApp
    7. Guardar respuesta en historial
    8. Programar seguimientos si aplica
    """
    try:
        # Parsear el payload
        body = await request.json()
        payload = WhatsAppWebhookPayload(**body)
        
        # Extraer datos del mensaje
        mensaje_texto = payload.get_text()
        telefono = payload.get_phone_number()
        nombre_contacto = payload.get_contact_name()
        mensaje_obj = payload.get_message()
        
        # Si no hay mensaje de texto, responder OK (puede ser un status update)
        if not mensaje_texto or not telefono:
            return {"status": "ok", "message": "No hay mensaje de texto para procesar"}
        
        # Obtener wam_id para evitar duplicados
        wam_id = mensaje_obj.id if mensaje_obj else None
        
        # Verificar si el mensaje ya fue procesado
        if wam_id:
            mensaje_existente = db.query(HistorialMensaje).filter(
                HistorialMensaje.wam_id == wam_id
            ).first()
            
            if mensaje_existente:
                return {"status": "ok", "message": "Mensaje ya procesado"}
        
        # ============================================
        # 1. OBTENER O CREAR CLIENTE
        # ============================================
        cliente = db.query(Cliente).filter(
            Cliente.telefono_whatsapp == telefono
        ).first()
        
        if not cliente:
            # Nuevo cliente
            cliente = Cliente(
                telefono_whatsapp=telefono,
                nombre_cliente=nombre_contacto,
                estado_embudo=EstadoEmbudo.FRIO
            )
            db.add(cliente)
            db.commit()
            db.refresh(cliente)
            
            # Registrar lead en Google Sheets
            await gsheets_service.agregar_lead(
                nombre=nombre_contacto,
                telefono=telefono,
                estado_embudo="frio"
            )
        else:
            # Actualizar última interacción
            cliente.fecha_ultima_interaccion = datetime.utcnow()
            if nombre_contacto and not cliente.nombre_cliente:
                cliente.nombre_cliente = nombre_contacto
            db.commit()
        
        # ============================================
        # 2. GESTIONAR SESIÓN DE 24 HORAS
        # ============================================
        sesion = db.query(SesionWhatsApp).filter(
            SesionWhatsApp.cliente_id == cliente.id,
            SesionWhatsApp.estado == EstadoSesion.ABIERTA
        ).first()
        
        ahora = datetime.utcnow()
        
        if sesion:
            # Verificar si la sesión expiró
            if sesion.fecha_vencimiento_24h < ahora:
                sesion.estado = EstadoSesion.CERRADA
                sesion = None
        
        if not sesion:
            # Crear nueva sesión (ventana de 24h empieza ahora)
            sesion = SesionWhatsApp(
                cliente_id=cliente.id,
                fecha_inicio=ahora,
                fecha_vencimiento_24h=ahora + timedelta(hours=24),
                estado=EstadoSesion.ABIERTA
            )
            db.add(sesion)
        
        db.commit()
        
        # ============================================
        # 3. GUARDAR MENSAJE ENTRANTE
        # ============================================
        mensaje_entrante = HistorialMensaje(
            cliente_id=cliente.id,
            wam_id=wam_id,
            emisor=Emisor.CLIENTE,
            contenido=mensaje_texto
        )
        db.add(mensaje_entrante)
        db.commit()
        
        # ============================================
        # 4. CANCELAR SEGUIMIENTOS PENDIENTES
        # ============================================
        # Si el cliente responde, cancelar seguimientos programados
        db.query(SeguimientoProgramado).filter(
            SeguimientoProgramado.cliente_id == cliente.id,
            SeguimientoProgramado.estado == EstadoSeguimiento.PENDIENTE
        ).update({"estado": EstadoSeguimiento.CANCELADO_POR_RESPUESTA})
        db.commit()
        
        # ============================================
        # 5. GENERAR RESPUESTA CON IA
        # ============================================
        respuesta_ia = await ai_service.generar_respuesta(
            db=db,
            cliente=cliente,
            mensaje_cliente=mensaje_texto
        )
        
        # ============================================
        # 6. PROCESAR ACCIONES DETECTADAS
        # ============================================
        if respuesta_ia.accion_detectada:
            await _procesar_accion(
                db=db,
                cliente=cliente,
                accion=respuesta_ia.accion_detectada,
                datos=respuesta_ia.datos_extraidos
            )
        
        # ============================================
        # 7. ENVIAR RESPUESTA POR WHATSAPP
        # ============================================
        resultado_envio = await whatsapp_service.enviar_mensaje_texto(
            telefono=telefono,
            mensaje=respuesta_ia.mensaje
        )
        
        # ============================================
        # 8. GUARDAR RESPUESTA EN HISTORIAL
        # ============================================
        mensaje_saliente = HistorialMensaje(
            cliente_id=cliente.id,
            wam_id=resultado_envio.get("message_id"),
            emisor=Emisor.IA,
            contenido=respuesta_ia.mensaje
        )
        db.add(mensaje_saliente)
        db.commit()
        
        # ============================================
        # 9. PROGRAMAR SEGUIMIENTOS
        # ============================================
        await _programar_seguimientos(db, cliente)
        
        # Marcar mensaje como leído
        if wam_id:
            await whatsapp_service.marcar_mensaje_leido(wam_id)
        
        return {
            "status": "ok",
            "message": "Mensaje procesado correctamente",
            "respuesta_enviada": resultado_envio.get("success", False)
        }
        
    except AttributeError as e:
        print(f"⚠️ Error de atributo en webhook: {e}")
        # Responder 200 a Meta para evitar reintentos
        return {"status": "error", "message": "Error de atributo en el procesamiento"}
    except ValueError as e:
        print(f"⚠️ Error de valor en webhook: {e}")
        return {"status": "error", "message": "Error de validación de datos"}
    except Exception as e:
        print(f"❌ Error procesando mensaje: {e}")
        # Siempre responder 200 a Meta para evitar reintentos
        return {"status": "error", "message": str(e)}


# ==============================================================================
# FUNCIONES AUXILIARES
# ==============================================================================

async def _procesar_accion(
    db: Session,
    cliente: Cliente,
    accion: str,
    datos: Optional[dict]
):
    """
    Procesa las acciones detectadas por la IA.
    """
    if accion == "solicitar_llamada":
        # Crear ticket de intervención humana
        ticket = TicketIntervencionHumana(
            cliente_id=cliente.id,
            motivo=MotivoTicket.SOLICITUD_LLAMADA
        )
        db.add(ticket)
        db.commit()
        
    elif accion == "escalar_humano":
        # Crear ticket urgente
        ticket = TicketIntervencionHumana(
            cliente_id=cliente.id,
            motivo=MotivoTicket.QUEJA_GRAVE
        )
        db.add(ticket)
        db.commit()
        
    elif accion == "lead_perdido":
        # Actualizar estado del embudo
        cliente.estado_embudo = EstadoEmbudo.PERDIDO_LIMPIO
        db.commit()
        
    elif accion == "objecion_precio":
        # Podría registrar para análisis posterior
        pass


async def _programar_seguimientos(db: Session, cliente: Cliente):
    """
    Programa seguimientos automáticos para el cliente.
    Solo si no hay seguimientos pendientes.
    """
    # Verificar si ya hay seguimientos pendientes
    seguimiento_existente = db.query(SeguimientoProgramado).filter(
        SeguimientoProgramado.cliente_id == cliente.id,
        SeguimientoProgramado.estado == EstadoSeguimiento.PENDIENTE
    ).first()
    
    if seguimiento_existente:
        return  # Ya hay un seguimiento programado
    
    ahora = datetime.utcnow()
    
    # Programar toque suave a las 3 horas
    seguimiento_3h = SeguimientoProgramado(
        cliente_id=cliente.id,
        tipo_seguimiento=TipoSeguimiento.TOQUE_SUAVE_3H,
        fecha_ejecucion=ahora + timedelta(hours=3),
        estado=EstadoSeguimiento.PENDIENTE
    )
    db.add(seguimiento_3h)
    
    # Programar gatillo de urgencia a las 24 horas
    seguimiento_24h = SeguimientoProgramado(
        cliente_id=cliente.id,
        tipo_seguimiento=TipoSeguimiento.GATILLO_ESCASEZ_24H,
        fecha_ejecucion=ahora + timedelta(hours=24),
        estado=EstadoSeguimiento.PENDIENTE
    )
    db.add(seguimiento_24h)
    
    db.commit()


# ==============================================================================
# ENDPOINTS ADICIONALES
# ==============================================================================

@router.get("/health")
async def health_check():
    """Endpoint de salud para verificar que el webhook está activo."""
    return StatusResponse(
        status="ok",
        message="Webhook activo y funcionando",
        data={"timestamp": datetime.utcnow().isoformat()}
    )
