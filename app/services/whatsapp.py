"""
Servicio de WhatsApp - Envío de mensajes via Meta Cloud API.
"""
import os
from typing import Optional
import httpx
from dotenv import load_dotenv

load_dotenv()


class WhatsAppService:
    """
    Servicio para enviar mensajes a través de WhatsApp Business API.
    Usa la Cloud API de Meta.
    """
    
    def __init__(self):
        self.token = os.getenv("WHATSAPP_TOKEN")
        self.phone_id = os.getenv("WHATSAPP_PHONE_ID")
        self.verify_token = os.getenv("WHATSAPP_VERIFY_TOKEN", "mi_token_secreto")
        
        self.api_url = f"https://graph.facebook.com/v18.0/{self.phone_id}/messages"
        
        if not self.token or not self.phone_id:
            print("⚠️ WHATSAPP_TOKEN o WHATSAPP_PHONE_ID no configurados.")
    
    def _get_headers(self) -> dict:
        """Headers para la API de Meta."""
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    async def enviar_mensaje_texto(
        self, 
        telefono: str, 
        mensaje: str
    ) -> dict:
        """
        Envía un mensaje de texto simple a un número de WhatsApp.
        
        Args:
            telefono: Número de teléfono con código de país (ej: 573001234567)
            mensaje: Texto del mensaje a enviar
            
        Returns:
            Respuesta de la API de Meta
        """
        if not self.token or not self.phone_id:
            return {
                "success": False,
                "error": "WhatsApp no configurado. Faltan credenciales."
            }
        
        # Limpiar número de teléfono (solo dígitos)
        telefono = "".join(filter(str.isdigit, telefono))
        
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": telefono,
            "type": "text",
            "text": {
                "preview_url": False,
                "body": mensaje
            }
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.api_url,
                    headers=self._get_headers(),
                    json=payload,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return {
                        "success": True,
                        "message_id": data.get("messages", [{}])[0].get("id"),
                        "data": data
                    }
                else:
                    return {
                        "success": False,
                        "status_code": response.status_code,
                        "error": response.text
                    }
                    
        except httpx.TimeoutException:
            return {
                "success": False,
                "error": "Timeout al conectar con WhatsApp API"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def enviar_mensaje_con_botones(
        self,
        telefono: str,
        mensaje: str,
        botones: list
    ) -> dict:
        """
        Envía un mensaje interactivo con botones (máximo 3).
        
        Args:
            telefono: Número de teléfono
            mensaje: Texto del mensaje
            botones: Lista de dict con {"id": "btn_1", "title": "Opción 1"}
        """
        if not self.token or not self.phone_id:
            return {"success": False, "error": "WhatsApp no configurado"}
        
        telefono = "".join(filter(str.isdigit, telefono))
        
        # Limitar a 3 botones (restricción de WhatsApp)
        botones = botones[:3]
        
        buttons_payload = [
            {"type": "reply", "reply": {"id": b["id"], "title": b["title"][:20]}}
            for b in botones
        ]
        
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": telefono,
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {"text": mensaje},
                "action": {"buttons": buttons_payload}
            }
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.api_url,
                    headers=self._get_headers(),
                    json=payload,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    return {"success": True, "data": response.json()}
                else:
                    return {"success": False, "error": response.text}
                    
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def enviar_mensaje_lista(
        self,
        telefono: str,
        mensaje: str,
        titulo_boton: str,
        secciones: list
    ) -> dict:
        """
        Envía un mensaje con lista de opciones.
        
        Args:
            telefono: Número de teléfono
            mensaje: Texto del mensaje
            titulo_boton: Texto del botón "Ver opciones"
            secciones: Lista de secciones con items
        """
        if not self.token or not self.phone_id:
            return {"success": False, "error": "WhatsApp no configurado"}
        
        telefono = "".join(filter(str.isdigit, telefono))
        
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": telefono,
            "type": "interactive",
            "interactive": {
                "type": "list",
                "body": {"text": mensaje},
                "action": {
                    "button": titulo_boton[:20],
                    "sections": secciones
                }
            }
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.api_url,
                    headers=self._get_headers(),
                    json=payload,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    return {"success": True, "data": response.json()}
                else:
                    return {"success": False, "error": response.text}
                    
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def marcar_mensaje_leido(self, wam_id: str) -> dict:
        """
        Marca un mensaje como leído (check azul).
        
        Args:
            wam_id: ID del mensaje de WhatsApp
        """
        if not self.token or not self.phone_id:
            return {"success": False, "error": "WhatsApp no configurado"}
        
        payload = {
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": wam_id
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.api_url,
                    headers=self._get_headers(),
                    json=payload,
                    timeout=10.0
                )
                return {"success": response.status_code == 200}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def verificar_webhook(
        self, 
        mode: str, 
        token: str, 
        challenge: str
    ) -> Optional[str]:
        """
        Verifica el webhook de Meta (usado en GET /webhook).
        
        Returns:
            El challenge si es válido, None si no
        """
        if mode == "subscribe" and token == self.verify_token:
            return challenge
        return None


# Instancia global del servicio
whatsapp_service = WhatsAppService()
