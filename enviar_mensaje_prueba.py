"""
Script para enviar un mensaje de prueba desde WhatsApp Business API
"""
import os
import requests
from dotenv import load_dotenv

load_dotenv()

def enviar_mensaje_prueba(numero_destino: str):
    """
    Envía un mensaje de plantilla a un número de WhatsApp.
    
    Args:
        numero_destino: Número con código de país (ejemplo: 573001234567)
    """
    
    phone_id = os.getenv("WHATSAPP_PHONE_ID")
    token = os.getenv("WHATSAPP_TOKEN")
    
    url = f"https://graph.facebook.com/v21.0/{phone_id}/messages"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Payload con la plantilla hello_world (viene por defecto en todas las cuentas)
    payload = {
        "messaging_product": "whatsapp",
        "to": numero_destino,
        "type": "template",
        "template": {
            "name": "hello_world",
            "language": {
                "code": "en_US"
            }
        }
    }
    
    print("=" * 70)
    print("📤 ENVIANDO MENSAJE DE PRUEBA VÍA WHATSAPP BUSINESS API")
    print("=" * 70)
    print(f"\n📱 Destinatario: +{numero_destino}")
    print(f"📋 Plantilla: hello_world")
    print(f"🔑 Phone ID: {phone_id}")
    
    try:
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code == 200:
            data = response.json()
            print(f"\n✅ ¡MENSAJE ENVIADO EXITOSAMENTE!")
            print(f"\n📊 Respuesta de Meta:")
            print(f"   - Message ID: {data['messages'][0]['id']}")
            print(f"   - Status: {data['messages'][0]['message_status']}")
            
            print(f"\n💡 IMPORTANTE:")
            print(f"   1. Revisa tu WhatsApp personal (+{numero_destino})")
            print(f"   2. Te llegará un mensaje del número de la escuela")
            print(f"   3. RESPONDE CUALQUIER COSA (\"Hola\", \"Info\", etc.)")
            print(f"   4. El bot debería responderte automáticamente")
            
            return True
        else:
            print(f"\n❌ ERROR {response.status_code}:")
            print(response.json())
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        return False
    
    finally:
        print("\n" + "=" * 70)

if __name__ == "__main__":
    print("\n🤖 Script de prueba de WhatsApp Business API\n")
    
    # Solicitar número de destino
    numero = input("📱 Ingresa TU número de WhatsApp (con código país, sin + ni espacios)\n   Ejemplo: 573001234567\n   Número: ")
    
    # Validar que el número solo contenga dígitos
    if not numero.isdigit():
        print("❌ Error: El número debe contener solo dígitos")
        exit(1)
    
    # Enviar mensaje
    enviar_mensaje_prueba(numero)
