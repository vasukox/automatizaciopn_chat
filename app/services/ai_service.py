"""
Servicio de Inteligencia Artificial - Conexión con OpenAI.
Gestiona la generación de respuestas y el análisis de intención.
"""
import os
from typing import List, Optional, Tuple
from openai import OpenAI
from dotenv import load_dotenv

from sqlalchemy.orm import Session
from app.models import (
    Cliente, HistorialMensaje, ConfiguracionPrompt, 
    CatalogoServicio, Emisor, EstadoEmbudo
)
from app.schemas import HistorialConversacion, RespuestaIA

load_dotenv()


class AIService:
    """
    Servicio principal de IA para el bot de conducción.
    Maneja la conversación con el cliente usando OpenAI.
    """
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            self.client = OpenAI(api_key=api_key)
        else:
            self.client = None
            print("⚠️ OPENAI_API_KEY no configurada. El servicio de IA no funcionará.")
        
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    
    def _obtener_prompt_maestro(self, db: Session) -> str:
        """Obtiene el prompt maestro desde la base de datos."""
        prompt = db.query(ConfiguracionPrompt).filter(
            ConfiguracionPrompt.nombre_prompt == "prompt_maestro",
            ConfiguracionPrompt.activo == True
        ).first()
        
        return prompt.texto_prompt if prompt else self._prompt_maestro_default()
    
    def _prompt_maestro_default(self) -> str:
        """Prompt por defecto si no hay uno en la BD."""
        return """
        Eres "Camilo", asesor comercial de una Escuela de Conducción.
        Tu misión es calificar al cliente, capturar sus datos y agendar una cita.
        
        REGLAS:
        - Mensajes cortos (máximo 2 oraciones)
        - Siempre termina con una pregunta
        - Usa 1-2 emojis máximo
        - Tono colombiano profesional: "Claro que sí", "De una", "Con gusto"
        - Nunca digas que eres un bot
        """
    
    def _obtener_catalogo(self, db: Session) -> str:
        """Obtiene el catálogo de servicios para inyectar en el prompt."""
        servicios = db.query(CatalogoServicio).filter(
            CatalogoServicio.activo == True
        ).all()
        
        if not servicios:
            return "No hay servicios disponibles en este momento."
        
        catalogo = "CATÁLOGO DE CURSOS:\n"
        for s in servicios:
            catalogo += f"- {s.nombre_curso}: ${s.precio:,.0f} COP\n"
            if s.descripcion_corta:
                catalogo += f"  ({s.descripcion_corta})\n"
        
        return catalogo
    
    def _construir_historial(
        self, 
        db: Session, 
        cliente_id: str, 
        limite: int = 10
    ) -> List[HistorialConversacion]:
        """
        Construye el historial de conversación para OpenAI.
        Limita a los últimos N mensajes para no exceder tokens.
        """
        mensajes = db.query(HistorialMensaje).filter(
            HistorialMensaje.cliente_id == cliente_id
        ).order_by(
            HistorialMensaje.fecha_hora.desc()
        ).limit(limite).all()
        
        # Invertir para orden cronológico
        mensajes = mensajes[::-1]
        
        historial = []
        for msg in mensajes:
            role = "user" if msg.emisor == Emisor.CLIENTE else "assistant"
            historial.append(HistorialConversacion(role=role, content=msg.contenido))
        
        return historial
    
    def _detectar_intencion(self, mensaje: str, respuesta: str) -> Tuple[Optional[str], Optional[dict]]:
        """
        Detecta intenciones especiales en el mensaje del cliente.
        Retorna (acción, datos_extraídos).
        """
        mensaje_lower = mensaje.lower()
        
        # Detectar solicitud de llamada
        palabras_llamada = ["llamar", "llamame", "llámame", "celular", "teléfono", "hablar"]
        if any(palabra in mensaje_lower for palabra in palabras_llamada):
            return ("solicitar_llamada", None)
        
        # Detectar objeción de precio
        palabras_precio = ["caro", "costoso", "precio", "muy caro", "no me alcanza"]
        if any(palabra in mensaje_lower for palabra in palabras_precio):
            return ("objecion_precio", None)
        
        # Detectar desinterés (salida limpia)
        palabras_desinteres = ["no me interesa", "no gracias", "ya no", "no quiero"]
        if any(palabra in mensaje_lower for palabra in palabras_desinteres):
            return ("lead_perdido", None)
        
        # Detectar queja o emergencia
        palabras_emergencia = ["queja", "reclamo", "accidente", "problema grave"]
        if any(palabra in mensaje_lower for palabra in palabras_emergencia):
            return ("escalar_humano", None)
        
        return (None, None)
    
    def _inyectar_prompt_objeciones(self, db: Session) -> str:
        """Obtiene el prompt de manejo de objeciones."""
        prompt = db.query(ConfiguracionPrompt).filter(
            ConfiguracionPrompt.nombre_prompt == "prompt_objeciones",
            ConfiguracionPrompt.activo == True
        ).first()
        
        return prompt.texto_prompt if prompt else ""
    
    async def generar_respuesta(
        self,
        db: Session,
        cliente: Cliente,
        mensaje_cliente: str
    ) -> RespuestaIA:
        """
        Genera una respuesta usando OpenAI basada en el contexto del cliente.
        
        Args:
            db: Sesión de base de datos
            cliente: Objeto Cliente con sus datos
            mensaje_cliente: Mensaje entrante del cliente
            
        Returns:
            RespuestaIA con el mensaje generado y acciones detectadas
        """
        if not self.client:
            return RespuestaIA(
                mensaje="¡Hola! En este momento estoy teniendo dificultades técnicas. "
                        "¿Podrías escribirme en unos minutos? 🙏",
                accion_detectada=None,
                datos_extraidos=None
            )
        
        # Construir el prompt del sistema
        prompt_maestro = self._obtener_prompt_maestro(db)
        catalogo = self._obtener_catalogo(db)
        
        # Información del cliente
        info_cliente = f"""
        INFORMACIÓN DEL CLIENTE ACTUAL:
        - Nombre: {cliente.nombre_cliente or 'No proporcionado'}
        - Teléfono: {cliente.telefono_whatsapp}
        - Estado en embudo: {cliente.estado_embudo.value}
        - Licencia de interés: {cliente.tipo_licencia_interes.value if cliente.tipo_licencia_interes else 'No definida'}
        - Experiencia previa: {cliente.experiencia_previa or 'No proporcionada'}
        """
        
        # Detectar intención antes de responder
        accion, datos = self._detectar_intencion(mensaje_cliente, "")
        
        # Si hay objeción de precio, inyectar prompt de objeciones
        prompt_extra = ""
        if accion == "objecion_precio":
            prompt_extra = self._inyectar_prompt_objeciones(db)
        
        system_prompt = f"""
        {prompt_maestro}
        
        {catalogo}
        
        {info_cliente}
        
        {prompt_extra}
        """
        
        # Construir historial de conversación
        historial = self._construir_historial(db, str(cliente.id))
        
        # Preparar mensajes para OpenAI
        messages = [{"role": "system", "content": system_prompt}]
        
        for h in historial:
            messages.append({"role": h.role, "content": h.content})
        
        # Agregar mensaje actual
        messages.append({"role": "user", "content": mensaje_cliente})
        
        try:
            # Llamar a OpenAI
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=300,
                temperature=0.7
            )
            
            respuesta_ia = response.choices[0].message.content.strip()
            
            # Detectar intención en la respuesta también
            if not accion:
                accion, datos = self._detectar_intencion(mensaje_cliente, respuesta_ia)
            
            return RespuestaIA(
                mensaje=respuesta_ia,
                accion_detectada=accion,
                datos_extraidos=datos
            )
            
        except Exception as e:
            print(f"❌ Error al llamar OpenAI: {e}")
            return RespuestaIA(
                mensaje="¡Hola! Dame un momento, estoy verificando algo. "
                        "¿En qué te puedo ayudar? 🚗",
                accion_detectada=None,
                datos_extraidos=None
            )
    
    def obtener_mensaje_seguimiento(
        self, 
        db: Session, 
        tipo_seguimiento: str,
        nombre_cliente: Optional[str] = None,
        hora_cita: Optional[str] = None
    ) -> str:
        """
        Obtiene el mensaje de seguimiento automático (Celery).
        
        Args:
            tipo_seguimiento: 'retargeting_3h', 'retargeting_24h', 'recordatorio_cita'
            nombre_cliente: Nombre para personalizar
            hora_cita: Hora de la cita para recordatorios
        """
        prompt = db.query(ConfiguracionPrompt).filter(
            ConfiguracionPrompt.nombre_prompt == tipo_seguimiento,
            ConfiguracionPrompt.activo == True
        ).first()
        
        if not prompt:
            return "¡Hola! ¿Pudiste ver la información que te envié? Quedo atento 👋"
        
        mensaje = prompt.texto_prompt
        
        # Reemplazar variables
        if nombre_cliente:
            mensaje = mensaje.replace("{nombre}", nombre_cliente)
        if hora_cita:
            mensaje = mensaje.replace("{hora}", hora_cita)
        
        return mensaje


# Instancia global del servicio
ai_service = AIService()
