# 🚗 Bot de Conducción API - WhatsApp

Agente de IA conversacional para escuelas de conducción que automatiza la atención al cliente, calificación de leads, agendamiento de citas y seguimientos inteligentes vía WhatsApp.

## 📋 Características

✅ **Conversación Natural con IA** - Respuestas generadas por OpenAI (GPT-4)  
✅ **Calificación Automática de Leads** - Detecta tipo de licencia, experiencia, urgencia  
✅ **Agendamiento de Citas** - Sincroniza con Google Sheets  
✅ **Seguimientos Inteligentes** - Automatizados con Celery (3h, 24h, recordatorios)  
✅ **Detección de Intenciones** - Escala a humano cuando es necesario  
✅ **Memoria Conversacional** - Historial completo en PostgreSQL  
✅ **Gestión de Ventana 24h** - Control de sesión WhatsApp  

---

## 🏗️ Arquitectura

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENTE (WhatsApp)                      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Meta Cloud API (Webhook)                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FastAPI (app/main.py)                      │
│  ┌─────────────┬──────────────┬──────────────┬────────────────┐ │
│  │  Webhooks   │  AI Service  │  WhatsApp    │  Google Sheets │ │
│  └─────────────┴──────────────┴──────────────┴────────────────┘ │
└────────────────────────────┬────────────────────────────────────┘
                             │
         ┌───────────────────┼───────────────────┐
         ▼                   ▼                   ▼
  ┌────────────┐      ┌────────────┐     ┌────────────┐
  │ PostgreSQL │      │   Redis    │     │  OpenAI    │
  │    (BD)    │      │  (Queue)   │     │    API     │
  └────────────┘      └────────────┘     └────────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │ Celery Worker   │
                    │ (Seguimientos)  │
                    └─────────────────┘
```

---

## 🚀 Inicio Rápido

### 1. Clonar y Configurar

```bash
# Clonar el repositorio
cd bot_conduccion_api

# Copiar variables de entorno
cp .env.example .env

# Editar .env con tus credenciales
# - OPENAI_API_KEY
# - WHATSAPP_TOKEN
# - WHATSAPP_PHONE_ID
# - WHATSAPP_VERIFY_TOKEN
```

### 2. Configurar Credenciales de Google Sheets (Opcional)

```bash
# 1. Ir a https://console.cloud.google.com/
# 2. Crear un proyecto
# 3. Habilitar Google Sheets API
# 4. Crear cuenta de servicio
# 5. Descargar JSON de credenciales
# 6. Colocar en: ./credentials/google_credentials.json
# 7. Compartir tu Google Sheet con el email de la cuenta de servicio
# 8. Agregar GOOGLE_SPREADSHEET_ID en .env
```

### 3. Levantar el Proyecto

```bash
# Opción A: Solo Base de Datos (sin credenciales aún)
docker-compose up -d db redis

# Opción B: Todo el stack (con credenciales configuradas)
docker-compose up -d

# Ver logs
docker-compose logs -f api
docker-compose logs -f celery_worker
```

### 4. Verificar que Funciona

```bash
# Health check de la API
curl http://localhost:8000/health

# Debería responder:
# {"status":"healthy","services":{"api":"running","database":"connected"}}
```

---

## 📁 Estructura del Proyecto

```
bot_conduccion_api/
│
├── docker-compose.yml       # Orquestador: PostgreSQL, Redis, API, Celery
├── Dockerfile               # Imagen Python 3.11 + FastAPI
├── requirements.txt         # Dependencias
├── init.sql                 # Schema + datos semilla (prompts, catálogo)
├── .env                     # Variables de entorno (NO subir a Git)
│
└── app/
    ├── main.py              # Punto de entrada FastAPI
    ├── celery_app.py        # Configuración de Celery
    ├── tasks.py             # Tareas de seguimiento automático
    │
    ├── config/
    │   └── database.py      # Conexión PostgreSQL + SQLAlchemy
    │
    ├── models/
    │   └── domain.py        # Modelos SQLAlchemy (8 tablas)
    │
    ├── schemas/
    │   └── payloads.py      # Validadores Pydantic
    │
    ├── services/
    │   ├── ai_service.py    # Conexión con OpenAI
    │   ├── whatsapp.py      # Envío de mensajes WhatsApp
    │   └── gsheets.py       # Sincronización Google Sheets
    │
    └── routes/
        └── webhooks.py      # Endpoints para WhatsApp
```

---

## 🔧 Endpoints Principales

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/` | Health check básico |
| `GET` | `/health` | Health check detallado |
| `GET` | `/webhook` | Verificación del webhook de Meta |
| `POST` | `/webhook` | Recepción de mensajes de WhatsApp |
| `GET` | `/webhook/health` | Health check del webhook |

---

## 🤖 Flujo de Procesamiento de Mensajes

```
1. Cliente envía mensaje por WhatsApp
   ↓
2. Meta envía POST a /webhook
   ↓
3. Parsear payload y extraer mensaje
   ↓
4. Obtener/crear cliente en BD
   ↓
5. Gestionar sesión de 24h
   ↓
6. Guardar mensaje entrante
   ↓
7. Cancelar seguimientos pendientes (si responde)
   ↓
8. Generar respuesta con OpenAI
   ↓
9. Detectar acciones (agendar cita, escalar humano, etc.)
   ↓
10. Enviar respuesta por WhatsApp
   ↓
11. Guardar respuesta en historial
   ↓
12. Programar nuevos seguimientos (3h, 24h)
```

---

## ⏰ Tareas de Celery (Seguimientos Automáticos)

### 1. **Toque Suave (3 horas)**
Si el cliente no responde en 3 horas, se envía:
> "¡Hola! 👋 Qué pena la intensidad. Solo quería saber si pudiste ver la info de los precios o si te quedó alguna duda. Quedo súper pendiente."

### 2. **Gatillo de Urgencia (24 horas)**
Si no responde en 24 horas:
> "¡Hola, buenos días! Te cuento que estamos cerrando agenda y solo me quedan 2 cupos en horario flexible 🚗. ¿Te gustaría que te reserve uno?"

### 3. **Recordatorio de Cita (1 hora antes)**
> "¡Hola {nombre}! Te recuerdo que te estamos esperando hoy a las {hora} 📍. ¿Nos confirmas que vienes?"

### Configuración de Celery Beat

```python
# Las tareas se ejecutan automáticamente:
- Cada 5 minutos: Revisar seguimientos pendientes
- Cada 1 hora: Enviar recordatorios de citas
```

---

## 📊 Modelos de Base de Datos

| Tabla | Descripción |
|-------|-------------|
| `clientes` | CRM - Información del cliente y estado en embudo |
| `sesiones_whatsapp` | Control de ventana de 24 horas |
| `historial_mensajes` | Memoria conversacional completa |
| `configuracion_prompts` | Prompts dinámicos de la IA |
| `agendamiento_citas` | Citas programadas |
| `seguimientos_programados` | Tareas de Celery pendientes |
| `tickets_intervencion_humana` | Casos escalados a humanos |
| `catalogo_servicios` | Precios y cursos disponibles |

---

## 🔐 Variables de Entorno

```bash
# PostgreSQL
POSTGRES_USER=bot_user
POSTGRES_PASSWORD=tu_password_seguro
POSTGRES_DB=bot_conduccion

# OpenAI
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxx

# WhatsApp Business API (Meta)
WHATSAPP_TOKEN=EAAxxxxxxxxxxxxxxxx
WHATSAPP_PHONE_ID=123456789012345
WHATSAPP_VERIFY_TOKEN=mi_token_secreto

# Google Sheets (Opcional)
GOOGLE_SPREADSHEET_ID=1ABC...XYZ
```

---

## 🧪 Testing Local (sin credenciales)

Puedes probar la API localmente sin credenciales externas:

```bash
# 1. Levantar solo la BD
docker-compose up -d db redis

# 2. Correr la API en modo desarrollo
cd app
python -m uvicorn main:app --reload

# 3. Probar endpoints
curl http://localhost:8000/
curl http://localhost:8000/health
```

**Nota:** Los servicios de IA, WhatsApp y Google Sheets devolverán mensajes de error amigables si no están configurados.

---

## 📦 Comandos Útiles

```bash
# Ver logs en tiempo real
docker-compose logs -f api
docker-compose logs -f celery_worker

# Reiniciar un servicio
docker-compose restart api

# Entrar a la BD
docker exec -it bot_conduccion_db psql -U bot_user -d bot_conduccion

# Ver tareas de Celery activas
docker exec -it bot_conduccion_celery celery -A app.celery_app inspect active

# Detener todo
docker-compose down

# Detener y eliminar volúmenes (⚠️ BORRA LA BD)
docker-compose down -v
```

---

## 🛠️ Obtener Credenciales

### OpenAI API Key
1. Ir a https://platform.openai.com/api-keys
2. Crear nueva clave
3. Copiar y pegar en `.env`

### WhatsApp Business API
1. Ir a https://developers.facebook.com/
2. Crear una app de WhatsApp Business
3. Configurar el webhook apuntando a: `https://tu-dominio.com/webhook`
4. Obtener:
   - `WHATSAPP_TOKEN` (Token de acceso)
   - `WHATSAPP_PHONE_ID` (ID del número de WhatsApp)
   - `WHATSAPP_VERIFY_TOKEN` (Token que tú defines)

### Google Sheets
Ver instrucciones en: `credentials/README.md`

---

## 🐛 Troubleshooting

**Error: "Docker Desktop no está corriendo"**
- Abrir Docker Desktop y esperar a que esté listo

**Error: "OPENAI_API_KEY no configurada"**
- Verificar que `.env` existe y tiene la clave

**Error: "WhatsApp no configurado"**
- Completar `WHATSAPP_TOKEN` y `WHATSAPP_PHONE_ID` en `.env`

**Los seguimientos no se ejecutan**
- Verificar que `celery_worker` y `celery_beat` están corriendo:
  ```bash
  docker-compose ps
  ```

---

## 📝 Próximos Pasos

1. ✅ Obtener credenciales de OpenAI
2. ✅ Configurar WhatsApp Business API
3. ✅ Configurar Google Sheets (opcional)
4. 🚀 Levantar todo el stack con `docker-compose up -d`
5. 🧪 Probar enviando mensajes desde WhatsApp
6. 📊 Monitorear logs para ver el flujo completo

---

## 👨‍💻 Arquitectura Técnica

**Stack:**
- **Backend:** FastAPI (Python 3.11)
- **BD:** PostgreSQL 16
- **Queue:** Redis 7
- **Worker:** Celery
- **IA:** OpenAI GPT-4o-mini
- **Messaging:** Meta WhatsApp Cloud API
- **Sheets:** Google Sheets API

**Patrones:**
- Repository Pattern (SQLAlchemy)
- Service Layer (AI, WhatsApp, Sheets)
- Task Queue (Celery + Redis)
- Webhook Pattern (FastAPI)

---

## 📄 Licencia

Proyecto privado para uso interno.

---

**¿Preguntas?** Revisa los logs con `docker-compose logs -f api` o `docker-compose logs -f celery_worker`
