"""
Script de prueba para verificar la conexión con OpenAI API
"""
import os
from dotenv import load_dotenv
from openai import OpenAI

# Cargar variables de entorno
load_dotenv()

def test_openai_connection():
    """Prueba básica de conexión con OpenAI"""
    
    api_key = os.getenv("OPENAI_API_KEY")
    
    if not api_key:
        print("❌ ERROR: OPENAI_API_KEY no encontrada en .env")
        return False
    
    print(f"✅ API Key cargada: {api_key[:20]}...")
    
    try:
        # Inicializar cliente de OpenAI
        client = OpenAI(api_key=api_key)
        
        print("\n🤖 Enviando mensaje de prueba a la IA...")
        
        # Hacer una llamada simple a la API
        response = client.chat.completions.create(
            model="gpt-4o-mini",  # Modelo más económico para pruebas
            messages=[
                {
                    "role": "system",
                    "content": "Eres Camilo, el asesor comercial de una escuela de conducción en Colombia."
                },
                {
                    "role": "user",
                    "content": "Hola, quisiera información sobre los cursos"
                }
            ],
            max_tokens=150,
            temperature=0.7
        )
        
        # Extraer la respuesta
        ia_response = response.choices[0].message.content
        
        print("\n✅ ¡Conexión exitosa con OpenAI!")
        print(f"\n📝 Respuesta de la IA (Camilo):\n{ia_response}")
        print(f"\n📊 Tokens utilizados: {response.usage.total_tokens}")
        print(f"   - Prompt: {response.usage.prompt_tokens}")
        print(f"   - Completación: {response.usage.completion_tokens}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR al conectar con OpenAI: {str(e)}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("🧪 PRUEBA DE CONEXIÓN CON OPENAI API")
    print("=" * 60)
    
    success = test_openai_connection()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ PRUEBA COMPLETADA CON ÉXITO")
    else:
        print("❌ PRUEBA FALLIDA")
    print("=" * 60)
