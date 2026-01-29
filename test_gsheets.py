"""
Script de prueba para verificar conexión con Google Sheets.
Ejecuta este archivo para confirmar que el bot puede escribir en tu hoja.
"""
import sys
import os
import asyncio

# Agregar el directorio app al path para importar los módulos
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.gsheets import gsheets_service
from datetime import datetime

async def probar_conexion():
    """Prueba la conexión con Google Sheets."""
    print("🔍 Iniciando prueba de Google Sheets...")
    print("")
    
    # Datos de prueba
    telefono_prueba = "573001234567"
    nombre_prueba = "Cliente Prueba"
    tipo_licencia = "B1"
    
    try:
        # 1. Probar agregar un lead
        print("📝 Intentando agregar un lead de prueba...")
        resultado_lead = await gsheets_service.agregar_lead(
            nombre=nombre_prueba,
            telefono=telefono_prueba,
            tipo_licencia=tipo_licencia,
            estado_embudo="frio",
            fuente="Prueba Manual"
        )
        
        if resultado_lead.get("success"):
            print("✅ Lead agregado exitosamente a la hoja 'Leads'")
        else:
            print(f"❌ Error al agregar lead: {resultado_lead.get('error')}")
            return False
        
        print("")
        
        # 2. Probar agregar una cita
        print("📅 Intentando agregar una cita de prueba...")
        fecha_cita = datetime.now().strftime("%Y-%m-%d 10:00 AM")
        
        resultado_cita = await gsheets_service.agregar_cita(
            nombre_cliente=nombre_prueba,
            telefono=telefono_prueba,
            fecha_hora=datetime.now(),
            tipo_licencia=tipo_licencia,
            notas="Cita de prueba - Sistema funcionando"
        )
        
        if resultado_cita.get("success"):
            print("✅ Cita agregada exitosamente a la hoja 'Citas'")
        else:
            print(f"❌ Error al agregar cita: {resultado_cita.get('error')}")
            return False
        
        print("")
        print("=" * 60)
        print("✅ ¡PRUEBA EXITOSA!")
        print("=" * 60)
        print("")
        print("Verifica tu Google Sheet:")
        print("https://docs.google.com/spreadsheets/d/1hpw0pTwDMDoWvozz60g_x_YH3aD5Nd2lMyrmXDgpaZs/edit")
        print("")
        print("Deberías ver:")
        print("- Una fila nueva en la pestaña 'Leads'")
        print("- Una fila nueva en la pestaña 'Citas'")
        print("")
        
        return True
        
    except FileNotFoundError as e:
        print(f"❌ Error: No se encontró el archivo de credenciales")
        print(f"   Verifica que exista: ./credentials/google_credentials.json")
        return False
    except Exception as e:
        print(f"❌ Error inesperado: {e}")
        print(f"   Tipo: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        print("")
        print("Posibles causas:")
        print("1. No compartiste la hoja con: bot-secretario@bot-escuela-conduccion.iam.gserviceaccount.com")
        print("2. Las pestañas 'Leads' o 'Citas' no existen en tu Google Sheet")
        print("3. El SPREADSHEET_ID es incorrecto en el .env")
        return False


if __name__ == "__main__":
    exito = asyncio.run(probar_conexion())
    sys.exit(0 if exito else 1)
