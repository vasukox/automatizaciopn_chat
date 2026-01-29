"""
Script de prueba para verificar la conexión con WhatsApp Business API
"""
import os
import requests
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

def test_whatsapp_connection():
    """Prueba básica de conexión con WhatsApp Business API"""
    
    # Obtener credenciales
    phone_id = os.getenv("WHATSAPP_PHONE_ID")
    token = os.getenv("WHATSAPP_TOKEN")
    
    if not phone_id or not token:
        print("❌ ERROR: Credenciales de WhatsApp no encontradas en .env")
        return False
    
    print("=" * 70)
    print("🧪 PRUEBA DE CONEXIÓN CON WHATSAPP BUSINESS API")
    print("=" * 70)
    
    print(f"\n✅ PHONE_ID cargado: {phone_id}")
    print(f"✅ TOKEN cargado: {token[:20]}...{token[-10:]}")
    
    # URL del endpoint de Meta
    url = f"https://graph.facebook.com/v21.0/{phone_id}"
    
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    try:
        print(f"\n🔍 Verificando identidad del número de WhatsApp...")
        print(f"   Endpoint: {url}")
        
        # Hacer petición GET para obtener info del phone number
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            print("\n✅ ¡CONEXIÓN EXITOSA CON WHATSAPP BUSINESS API!")
            print(f"\n📱 Información del número:")
            print(f"   - ID: {data.get('id', 'N/A')}")
            print(f"   - Número verificado: {data.get('verified_name', 'N/A')}")
            print(f"   - Display name: {data.get('display_phone_number', 'N/A')}")
            print(f"   - Quality rating: {data.get('quality_rating', 'N/A')}")
            
            print(f"\n🎯 Tu bot está listo para enviar y recibir mensajes")
            return True
            
        elif response.status_code == 401:
            print("\n❌ ERROR 401: TOKEN INVÁLIDO")
            print("   El token de acceso no es válido o expiró.")
            print("   Verifica que copiaste el token correctamente.")
            return False
            
        elif response.status_code == 403:
            print("\n❌ ERROR 403: ACCESO DENEGADO")
            print("   No tienes permisos para acceder a este Phone Number ID.")
            print("   Verifica que el PHONE_ID sea correcto.")
            return False
            
        else:
            print(f"\n❌ ERROR {response.status_code}: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"\n❌ ERROR DE CONEXIÓN: {str(e)}")
        return False

def get_webhook_verification_info():
    """Muestra la información para configurar el webhook"""
    verify_token = os.getenv("WHATSAPP_VERIFY_TOKEN")
    
    print("\n" + "=" * 70)
    print("🔗 INFORMACIÓN PARA CONFIGURAR EL WEBHOOK EN META")
    print("=" * 70)
    
    print(f"\n📋 Cuando configures el webhook en Meta, usa:")
    print(f"   - Callback URL: https://TU_DOMINIO/webhooks/whatsapp")
    print(f"   - Verify Token: {verify_token}")
    
    print(f"\n💡 IMPORTANTE:")
    print(f"   1. Primero debes exponer tu API con ngrok o un dominio público")
    print(f"   2. Luego ir a Meta Developer Console")
    print(f"   3. Configuración > WhatsApp > Configuración del webhook")
    print(f"   4. Pegar la URL y el Verify Token")
    print(f"   5. Suscribirse a 'messages' en los eventos")

if __name__ == "__main__":
    success = test_whatsapp_connection()
    
    if success:
        get_webhook_verification_info()
    
    print("\n" + "=" * 70)
    if success:
        print("✅ PRUEBA COMPLETADA CON ÉXITO")
    else:
        print("❌ PRUEBA FALLIDA - Revisa tus credenciales")
    print("=" * 70)
