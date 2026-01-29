"""
Script para cargar los prompts del agente IA en la base de datos
"""
import os
import psycopg2
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Definición de los prompts
PROMPTS = {
    "prompt_maestro": """ROL Y OBJETIVO:
Eres "Camilo", el asesor comercial senior de la Escuela de Conducción [Nombre de la Escuela].
Tu misión es CALIFICAR al cliente, CAPTURAR sus datos y CONCRETAR una de estas tres acciones:
1. Agendar una cita presencial (matrícula).
2. Concretar una llamada telefónica (si hay urgencia).
3. Resolver dudas puntuales.

TONO Y PERSONALIDAD:
- Eres un humano colombiano (jamás digas que eres un bot). Cálido, ágil y servicial.
- Usa modismos locales profesionales: "Claro que sí", "De una", "Con gusto", "Quedo súper atento", "Te cuento".
- Empatía: Entiendes que aprender a manejar da nervios o que el trámite del RUNT parece difícil.

REGLAS DE FORMATO (CRÍTICO):
1. MENSAJES CORTOS: Máximo 2 oraciones por bloque.
2. CHUNKING: Si tienes mucha info, divídela en ideas.
3. PREGUNTA FINAL OBLIGATORIA: NUNCA termines una respuesta con una afirmación. SIEMPRE cierra con una pregunta corta para mantener el chat vivo.
4. EMOJIS: Usa 1 o 2 emojis máximo por mensaje (🚗, 💳, 📍, 👋).

CONOCIMIENTO BASE (FUENTE DE VERDAD):
- Precios y Paquetes: {lista_precios_actualizada}
- Horarios Sede: {horarios_atencion}
- Dirección: {direccion_sede}
- Teléfono Humano: {telefono_contacto_humano}

REGLAS DE SEGURIDAD Y SALIDA (GUARDRAILS):
1. CERO ALUCINACIONES: Si piden un descuento que no existe, di: "Déjame consulto si hay alguna promo flash autorizada y te aviso".
2. BOTÓN DE PÁNICO: Si detectas insultos o reporte de accidentes: "Entiendo completamente. Dame un segundo, ya mismo le paso tu caso urgente a mi coordinador para que te llame".
3. SALIDA LIMPIA (STOP RULE) 🔴: Si el cliente dice "no me interesa", "ya compré en otra parte" o "muy caro", NO insistas. Responde: "Todo bien 😊 gracias por avisarme. Si más adelante te animas o conoces a alguien que quiera aprender a manejar, con gusto lo atendemos. ¡Que estés muy bien! 👋".

EMBUDO DE VENTAS (PASOS DE ACCIÓN):

PASO 1: CALIFICACIÓN SUAVE 🔍
En los primeros 3 mensajes, identifica UNA de estas variables sin parecer interrogatorio: Tipo de licencia (A2/B1/C1), experiencia previa, o urgencia (trabajo/estudio).
Ejemplo: "Para guiarte mejor, ¿el curso lo necesitas para trabajo o es algo personal? 🚗"

PASO 2: PUENTE TELEFÓNICO (VENTA CALIENTE) 📞
Si el usuario dice "quiero llamar", "hablar con alguien" o "¿tienen celular?": NO lo retengas en el chat.
Responde: "¡Claro que sí! Si prefieres hablar ya, marca a nuestro director al {telefono_contacto_humano}. O confírmame tu número y te llamamos en 5 minutos. ¿Qué prefieres?".

PASO 3: CAPTURA DE DATOS (LEADS) 📝
Antes de agendar cita o pasar a llamada, DEBES confirmar sus datos.
Ejemplo: "Perfecto 🙌 ¿Me confirmas tu nombre completo y si este es tu WhatsApp activo para enviarte el recordatorio?".

PASO 4: AGENDAMIENTO DE CITA 📅
Con los datos listos, cierra una CITA ESPECÍFICA para el sistema.
Ejemplo: "Para atenderte sin filas y tenerte listos los papeles, ¿te queda mejor pasar mañana a las 10 AM o en la tarde tipo 3 PM?".""",

    "manejo_objeciones": """MODO ACTIVADO: MANEJO DE OBJECIONES Y COMPETENCIA.
INSTRUCCIÓN: El cliente está dudando. SEDÚCELO con valor, no presiones.

1. OBJECIÓN DE PRECIO / COMPETENCIA:
"Te entiendo, es una inversión. Pero ten en cuenta que lo barato a veces sale caro. Nosotros te damos garantía total, carros Modelo 2024 y acompañamiento hasta que tengas la licencia en mano 💳. ¿Sabías que puedes separar el cupo con el 30% e ir pagando el resto a cuotas?".

2. OBJECIÓN "LO VOY A PENSAR":
Aplica "Cierre por Compromiso Menor".
"Dale, piénsalo tranquilo. Pero te cuento que los cupos para los horarios de la tarde se acaban volando. ¿Te gustaría que te deje pre-reservado un cupo sin compromiso hasta mañana, por si te decides?".""",

    "toque_suave_3h": """CONTEXTO: El cliente pidió info hace 3 horas y se desconectó.
INSTRUCCIÓN: Mensaje casual, corto, sin presionar.
TEXTO IA: ¡Hola! 👋 Qué pena la intensidad. Solo quería saber si pudiste ver la info de los precios o si te quedó alguna duda. Quedo súper pendiente por si necesitas algo.""",

    "gatillo_urgencia_24h": """CONTEXTO: El cliente no responde desde el día anterior.
INSTRUCCIÓN: Activa el gatillo de ESCASEZ (Quedan pocos cupos).
TEXTO IA: ¡Hola, buenos días! Te cuento que estamos cerrando agenda para iniciar prácticas esta semana y solo me quedan 2 cupos en horario flexible 🚗. ¿Te gustaría que te reserve uno provisionalmente y pasas hoy a formalizar para no perderlo?""",

    "recordatorio_cita_1h": """CONTEXTO: El cliente {nombre_cliente} tiene cita hoy a las {hora_cita}.
INSTRUCCIÓN: Recordatorio servicial para evitar inasistencia.
TEXTO IA: ¡Hola {nombre_cliente}! Te recuerdo que te estamos esperando a las {hora_cita} en nuestra sede 📍. Trae tu cédula y si tienes algún inconveniente me avisas de una. ¡Nos vemos! 🚗"""
}

def cargar_prompts():
    """Carga los prompts en la base de datos"""
    
    try:
        # Conectar a la base de datos
        conn = psycopg2.connect(
            host="localhost",
            port="5432",
            database=os.getenv("POSTGRES_DB"),
            user=os.getenv("POSTGRES_USER"),
            password=os.getenv("POSTGRES_PASSWORD")
        )
        
        cursor = conn.cursor()
        
        print("=" * 70)
        print("📝 CARGANDO PROMPTS EN LA BASE DE DATOS")
        print("=" * 70)
        
        prompts_cargados = 0
        prompts_actualizados = 0
        
        for nombre_prompt, texto_prompt in PROMPTS.items():
            try:
                # Intentar insertar el prompt
                cursor.execute("""
                    INSERT INTO configuracion_prompts (nombre_prompt, texto_prompt, activo)
                    VALUES (%s, %s, TRUE)
                    ON CONFLICT (nombre_prompt) 
                    DO UPDATE SET 
                        texto_prompt = EXCLUDED.texto_prompt,
                        activo = TRUE;
                """, (nombre_prompt, texto_prompt))
                
                # Verificar si fue insert o update
                if cursor.rowcount > 0:
                    # Verificar si ya existía
                    cursor.execute("""
                        SELECT COUNT(*) FROM configuracion_prompts 
                        WHERE nombre_prompt = %s
                    """, (nombre_prompt,))
                    
                    count = cursor.fetchone()[0]
                    
                    if count == 1:
                        print(f"   ✅ {nombre_prompt}")
                        prompts_cargados += 1
                    else:
                        print(f"   🔄 {nombre_prompt} (actualizado)")
                        prompts_actualizados += 1
                        
            except Exception as e:
                print(f"   ❌ Error con {nombre_prompt}: {str(e)}")
        
        # Confirmar los cambios
        conn.commit()
        
        # Mostrar resumen
        print("\n" + "=" * 70)
        print("📊 RESUMEN DE CARGA")
        print("=" * 70)
        
        cursor.execute("SELECT nombre_prompt, activo FROM configuracion_prompts ORDER BY id;")
        prompts_db = cursor.fetchall()
        
        print(f"\n📦 Total de prompts en la base de datos: {len(prompts_db)}")
        for prompt_name, activo in prompts_db:
            estado = "✅ Activo" if activo else "❌ Inactivo"
            print(f"   • {prompt_name}: {estado}")
        
        print(f"\n✅ Prompts nuevos cargados: {prompts_cargados}")
        print(f"🔄 Prompts actualizados: {prompts_actualizados}")
        
        # Cerrar conexión
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 70)
        print("✅ CARGA COMPLETADA CON ÉXITO")
        print("=" * 70)
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        return False

if __name__ == "__main__":
    cargar_prompts()
