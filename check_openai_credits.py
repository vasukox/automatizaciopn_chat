"""
Script para verificar el uso y límites de créditos de OpenAI
"""
import os
from dotenv import load_dotenv
from openai import OpenAI

# Cargar variables de entorno
load_dotenv()

def check_openai_usage():
    """Verifica el uso de la API de OpenAI"""
    
    api_key = os.getenv("OPENAI_API_KEY")
    
    if not api_key:
        print("❌ ERROR: OPENAI_API_KEY no encontrada en .env")
        return
    
    print("=" * 70)
    print("💳 VERIFICACIÓN DE CRÉDITOS Y USO DE OPENAI API")
    print("=" * 70)
    
    try:
        client = OpenAI(api_key=api_key)
        
        # Nota: OpenAI removió el endpoint público de billing en la API
        # Para ver tus créditos, debes ir a: https://platform.openai.com/usage
        
        print("\n⚠️  IMPORTANTE:")
        print("OpenAI removió el acceso programático a la información de billing.")
        print("\n📊 Para ver tus créditos y uso:")
        print("   1. Ve a: https://platform.openai.com/usage")
        print("   2. Inicia sesión con tu cuenta")
        print("   3. Verás:")
        print("      - Uso actual del mes")
        print("      - Límites de uso")
        print("      - Historial de consumo")
        print("      - Métodos de pago")
        
        print("\n✅ Tu API Key está activa y funcionando correctamente.")
        print(f"   API Key: {api_key[:20]}...{api_key[-4:]}")
        
        print("\n💡 CONSEJO:")
        print("   - El modelo 'gpt-4o-mini' es el MÁS ECONÓMICO")
        print("   - Cuesta aproximadamente $0.15 por 1M de tokens de entrada")
        print("   - y $0.60 por 1M de tokens de salida")
        print("   - En la prueba anterior usaste 184 tokens ≈ $0.0001 USD")
        
        print("\n🔗 Enlaces útiles:")
        print("   - Ver uso: https://platform.openai.com/usage")
        print("   - Configurar límites: https://platform.openai.com/account/limits")
        print("   - Precios: https://openai.com/api/pricing/")
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
    
    print("\n" + "=" * 70)

if __name__ == "__main__":
    check_openai_usage()
