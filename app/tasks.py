"""
Tareas de Celery para seguimientos automáticos.
Estas tareas se ejecutan en segundo plano para enviar mensajes programados.
"""
from datetime import datetime, timedelta
from typing import List

from sqlalchemy.orm import Session

from app.celery_app import celery_app
from app.config import SessionLocal
from app.models import (
    SeguimientoProgramado, Cliente, AgendamientoCita,
    EstadoSeguimiento, TipoSeguimiento, EstadoCita
)
from app.services import ai_service, whatsapp_service


def get_db() -> Session:
    """Obtiene una sesión de base de datos para las tareas."""
    return SessionLocal()


# ==============================================================================
# TAREA PRINCIPAL: EJECUTAR SEGUIMIENTOS PENDIENTES
# ==============================================================================

@celery_app.task(name="app.tasks.ejecutar_seguimientos_pendientes")
def ejecutar_seguimientos_pendientes():
    """
    Tarea que se ejecuta cada 5 minutos (configurada en celery_app).
    Busca todos los seguimientos pendientes cuya fecha de ejecución ya pasó
    y los ejecuta.
    """
    db = get_db()
    
    try:
        ahora = datetime.utcnow()
        
        # Buscar seguimientos pendientes que ya deberían ejecutarse
        seguimientos = db.query(SeguimientoProgramado).filter(
            SeguimientoProgramado.estado == EstadoSeguimiento.PENDIENTE,
            SeguimientoProgramado.fecha_ejecucion <= ahora
        ).all()
        
        if not seguimientos:
            print("✅ No hay seguimientos pendientes para ejecutar")
            return {"ejecutados": 0}
        
        print(f"📋 Ejecutando {len(seguimientos)} seguimientos...")
        
        ejecutados = 0
        for seguimiento in seguimientos:
            try:
                # Ejecutar el seguimiento
                resultado = _ejecutar_seguimiento(db, seguimiento)
                
                if resultado["success"]:
                    ejecutados += 1
                    # Marcar como ejecutado
                    seguimiento.estado = EstadoSeguimiento.EJECUTADO
                else:
                    print(f"⚠️ Error en seguimiento {seguimiento.id}: {resultado.get('error')}")
                
            except Exception as e:
                print(f"❌ Error ejecutando seguimiento {seguimiento.id}: {e}")
        
        db.commit()
        
        print(f"✅ Seguimientos ejecutados: {ejecutados}/{len(seguimientos)}")
        return {"ejecutados": ejecutados, "total": len(seguimientos)}
        
    except Exception as e:
        print(f"❌ Error en ejecutar_seguimientos_pendientes: {e}")
        return {"error": str(e)}
    finally:
        db.close()


def _ejecutar_seguimiento(db: Session, seguimiento: SeguimientoProgramado) -> dict:
    """
    Ejecuta un seguimiento específico enviando el mensaje por WhatsApp.
    """
    # Obtener el cliente
    cliente = db.query(Cliente).filter(Cliente.id == seguimiento.cliente_id).first()
    
    if not cliente:
        return {"success": False, "error": "Cliente no encontrado"}
    
    # Mapear tipo de seguimiento a nombre de prompt
    tipo_a_prompt = {
        TipoSeguimiento.TOQUE_SUAVE_3H: "retargeting_3h",
        TipoSeguimiento.GATILLO_ESCASEZ_24H: "retargeting_24h",
        TipoSeguimiento.RECORDATORIO_CITA_1H: "recordatorio_cita",
    }
    
    nombre_prompt = tipo_a_prompt.get(seguimiento.tipo_seguimiento)
    
    if not nombre_prompt:
        return {"success": False, "error": "Tipo de seguimiento desconocido"}
    
    # Obtener el mensaje del servicio de IA
    mensaje = ai_service.obtener_mensaje_seguimiento(
        db=db,
        tipo_seguimiento=nombre_prompt,
        nombre_cliente=cliente.nombre_cliente
    )
    
    # Enviar por WhatsApp (sin await porque Celery no es async)
    import asyncio
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        resultado = loop.run_until_complete(
            whatsapp_service.enviar_mensaje_texto(
                telefono=cliente.telefono_whatsapp,
                mensaje=mensaje
            )
        )
        
        if resultado.get("success"):
            print(f"✅ Seguimiento enviado a {cliente.telefono_whatsapp}")
            return {"success": True}
        else:
            return {"success": False, "error": resultado.get("error")}
            
    except Exception as e:
        return {"success": False, "error": str(e)}
    finally:
        loop.close()


# ==============================================================================
# TAREA: ENVIAR RECORDATORIOS DE CITAS
# ==============================================================================

@celery_app.task(name="app.tasks.enviar_recordatorios_citas")
def enviar_recordatorios_citas():
    """
    Tarea que se ejecuta cada hora (configurada en celery_app).
    Busca citas que ocurrirán en 1 hora y envía recordatorio si no se ha enviado.
    """
    db = get_db()
    
    try:
        ahora = datetime.utcnow()
        # Rango: entre 1 hora y 1.5 horas desde ahora
        inicio_ventana = ahora + timedelta(hours=1)
        fin_ventana = ahora + timedelta(hours=1, minutes=30)
        
        # Buscar citas en ese rango que no tienen recordatorio enviado
        citas = db.query(AgendamientoCita).filter(
            AgendamientoCita.fecha_hora_cita >= inicio_ventana,
            AgendamientoCita.fecha_hora_cita <= fin_ventana,
            AgendamientoCita.estado == EstadoCita.AGENDADA,
            AgendamientoCita.recordatorio_enviado == False
        ).all()
        
        if not citas:
            print("✅ No hay citas próximas para recordar")
            return {"enviados": 0}
        
        print(f"📋 Enviando recordatorios para {len(citas)} citas...")
        
        enviados = 0
        for cita in citas:
            try:
                resultado = _enviar_recordatorio_cita(db, cita)
                
                if resultado["success"]:
                    enviados += 1
                    cita.recordatorio_enviado = True
                
            except Exception as e:
                print(f"❌ Error enviando recordatorio de cita {cita.id}: {e}")
        
        db.commit()
        
        print(f"✅ Recordatorios enviados: {enviados}/{len(citas)}")
        return {"enviados": enviados, "total": len(citas)}
        
    except Exception as e:
        print(f"❌ Error en enviar_recordatorios_citas: {e}")
        return {"error": str(e)}
    finally:
        db.close()


def _enviar_recordatorio_cita(db: Session, cita: AgendamientoCita) -> dict:
    """
    Envía un recordatorio de cita 1 hora antes.
    """
    # Obtener el cliente
    cliente = db.query(Cliente).filter(Cliente.id == cita.cliente_id).first()
    
    if not cliente:
        return {"success": False, "error": "Cliente no encontrado"}
    
    # Formatear hora de la cita
    hora_cita = cita.fecha_hora_cita.strftime("%I:%M %p")
    
    # Obtener mensaje de recordatorio
    mensaje = ai_service.obtener_mensaje_seguimiento(
        db=db,
        tipo_seguimiento="recordatorio_cita",
        nombre_cliente=cliente.nombre_cliente,
        hora_cita=hora_cita
    )
    
    # Enviar por WhatsApp
    import asyncio
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        resultado = loop.run_until_complete(
            whatsapp_service.enviar_mensaje_texto(
                telefono=cliente.telefono_whatsapp,
                mensaje=mensaje
            )
        )
        
        if resultado.get("success"):
            print(f"✅ Recordatorio enviado a {cliente.telefono_whatsapp} para cita a las {hora_cita}")
            return {"success": True}
        else:
            return {"success": False, "error": resultado.get("error")}
            
    except Exception as e:
        return {"success": False, "error": str(e)}
    finally:
        loop.close()


# ==============================================================================
# TAREA MANUAL: PROGRAMAR SEGUIMIENTO ESPECÍFICO
# ==============================================================================

@celery_app.task(name="app.tasks.programar_seguimiento")
def programar_seguimiento(cliente_id: str, tipo_seguimiento: str, minutos: int):
    """
    Tarea para programar un seguimiento específico (útil para testing).
    
    Args:
        cliente_id: UUID del cliente
        tipo_seguimiento: 'toque_suave_3h', 'gatillo_escasez_24h', etc.
        minutos: En cuántos minutos se debe ejecutar
    """
    db = get_db()
    
    try:
        from uuid import UUID
        cliente_uuid = UUID(cliente_id)
        
        # Crear el seguimiento
        seguimiento = SeguimientoProgramado(
            cliente_id=cliente_uuid,
            tipo_seguimiento=TipoSeguimiento[tipo_seguimiento.upper()],
            fecha_ejecucion=datetime.utcnow() + timedelta(minutes=minutos),
            estado=EstadoSeguimiento.PENDIENTE
        )
        
        db.add(seguimiento)
        db.commit()
        
        print(f"✅ Seguimiento programado para {minutos} minutos")
        return {"success": True, "seguimiento_id": str(seguimiento.id)}
        
    except Exception as e:
        print(f"❌ Error programando seguimiento: {e}")
        return {"success": False, "error": str(e)}
    finally:
        db.close()
