"""
Script para verificar los prompts cargados en la base de datos
"""
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def verificar_prompts():
    """Muestra todos los prompts almacenados en la base de datos"""
    
    try:
        conn = psycopg2.connect(
            host="localhost",
            port="5432",
            database=os.getenv("POSTGRES_DB"),
            user=os.getenv("POSTGRES_USER"),
            password=os.getenv("POSTGRES_PASSWORD")
        )
        
        cursor = conn.cursor()
        
        # Obtener todos los prompts
        cursor.execute("""
            SELECT id, nombre_prompt, 
                   LEFT(texto_prompt, 100) as preview,
                   LENGTH(texto_prompt) as longitud,
                   activo 
            FROM configuracion_prompts 
            ORDER BY id;
        """)
        
        prompts = cursor.fetchall()
        
        print("=" * 80)
        print("📋 PROMPTS ALMACENADOS EN LA BASE DE DATOS")
        print("=" * 80)
        
        for id, nombre, preview, longitud, activo in prompts:
            estado = "✅" if activo else "❌"
            print(f"\n{estado} ID: {id} | {nombre}")
            print(f"   Longitud: {longitud} caracteres")
            print(f"   Preview: {preview}...")
        
        print("\n" + "=" * 80)
        print(f"📊 Total: {len(prompts)} prompts")
        print("=" * 80)
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")

if __name__ == "__main__":
    verificar_prompts()
