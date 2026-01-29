"""
Script de prueba para verificar la conexión con PostgreSQL
"""
import os
import psycopg2
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

def test_postgres_connection():
    """Prueba básica de conexión con PostgreSQL"""
    
    # Obtener credenciales
    db_user = os.getenv("POSTGRES_USER")
    db_password = os.getenv("POSTGRES_PASSWORD")
    db_name = os.getenv("POSTGRES_DB")
    db_host = "localhost"  # Docker expone el puerto en localhost
    db_port = "5432"
    
    print("=" * 70)
    print("🧪 PRUEBA DE CONEXIÓN CON POSTGRESQL")
    print("=" * 70)
    
    print(f"\n📋 Configuración:")
    print(f"   - Host: {db_host}")
    print(f"   - Port: {db_port}")
    print(f"   - Database: {db_name}")
    print(f"   - User: {db_user}")
    
    try:
        print(f"\n🔍 Intentando conectar a PostgreSQL...")
        
        # Intentar conexión
        conn = psycopg2.connect(
            host=db_host,
            port=db_port,
            database=db_name,
            user=db_user,
            password=db_password
        )
        
        # Crear cursor
        cursor = conn.cursor()
        
        # Verificar versión de PostgreSQL
        cursor.execute("SELECT version();")
        db_version = cursor.fetchone()[0]
        
        print(f"\n✅ ¡CONEXIÓN EXITOSA!")
        print(f"\n📊 Versión de PostgreSQL:")
        print(f"   {db_version[:60]}...")
        
        # Verificar si existen las tablas del proyecto
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)
        
        tables = cursor.fetchall()
        
        if tables:
            print(f"\n📦 Tablas encontradas en la base de datos:")
            for table in tables:
                print(f"   ✅ {table[0]}")
        else:
            print(f"\n⚠️  No hay tablas creadas todavía.")
            print(f"   Necesitas ejecutar el script SQL para crear las tablas.")
        
        # Cerrar conexión
        cursor.close()
        conn.close()
        
        return True
        
    except psycopg2.OperationalError as e:
        print(f"\n❌ ERROR DE CONEXIÓN:")
        print(f"   {str(e)}")
        print(f"\n💡 Posibles causas:")
        print(f"   1. Docker no está corriendo")
        print(f"   2. PostgreSQL no se levantó correctamente")
        print(f"   3. Credenciales incorrectas en .env")
        print(f"\n🔧 Solución:")
        print(f"   1. Inicia Docker Desktop")
        print(f"   2. Ejecuta: docker-compose up -d")
        print(f"   3. Espera unos segundos y vuelve a probar")
        return False
        
    except Exception as e:
        print(f"\n❌ ERROR INESPERADO: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_postgres_connection()
    
    print("\n" + "=" * 70)
    if success:
        print("✅ PRUEBA COMPLETADA CON ÉXITO")
    else:
        print("❌ PRUEBA FALLIDA")
    print("=" * 70)
