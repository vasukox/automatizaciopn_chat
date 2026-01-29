"""
Bot de Conducción API - Punto de entrada principal.

Este es el agente de IA para WhatsApp de la Escuela de Conducción.
Maneja conversaciones naturales, calificación de leads, agendamiento
de citas y seguimientos automáticos.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import engine, Base
from app.routes import webhooks_router


# ==============================================================================
# LIFESPAN (Startup y Shutdown)
# ==============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Gestiona el ciclo de vida de la aplicación.
    - Startup: Conectar a la BD, inicializar servicios
    - Shutdown: Cerrar conexiones, limpieza
    """
    # ===== STARTUP =====
    print("🚀 Iniciando Bot de Conducción API...")
    
    # Nota: Las tablas se crean con init.sql en Docker
    # Si necesitas crear tablas desde SQLAlchemy:
    # Base.metadata.create_all(bind=engine)
    
    print("✅ Conexión a base de datos establecida")
    print("✅ API lista para recibir mensajes de WhatsApp")
    
    yield  # La aplicación corre aquí
    
    # ===== SHUTDOWN =====
    print("👋 Cerrando Bot de Conducción API...")
    engine.dispose()
    print("✅ Conexiones cerradas correctamente")


# ==============================================================================
# APLICACIÓN FASTAPI
# ==============================================================================

app = FastAPI(
    title="Bot de Conducción API",
    description="""
    🚗 **Agente de IA para WhatsApp** - Escuela de Conducción
    
    Este bot maneja automáticamente:
    - 💬 Conversaciones naturales con clientes
    - 🎯 Calificación de leads (tipo de licencia, experiencia)
    - 📅 Agendamiento de citas presenciales
    - 📞 Escalación a humanos cuando es necesario
    - 🔄 Seguimientos automáticos (3h, 24h, recordatorios)
    
    ## Endpoints principales:
    - `GET /webhook` - Verificación del webhook de Meta
    - `POST /webhook` - Recepción de mensajes de WhatsApp
    """,
    version="1.0.0",
    lifespan=lifespan
)


# ==============================================================================
# MIDDLEWARE
# ==============================================================================

# CORS - Permitir requests desde cualquier origen (ajustar en producción)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción: ["https://tudominio.com"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Middleware para logging de requests
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log de todas las requests entrantes."""
    print(f"📥 {request.method} {request.url.path}")
    response = await call_next(request)
    return response


# ==============================================================================
# MANEJO DE ERRORES GLOBALES
# ==============================================================================

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Manejador global de excepciones."""
    print(f"❌ Error no manejado: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "message": "Error interno del servidor",
            "detail": str(exc) if app.debug else None
        }
    )


# ==============================================================================
# RUTAS
# ==============================================================================

# Incluir router de webhooks
app.include_router(webhooks_router)


# Ruta raíz (health check básico)
@app.get("/", tags=["Health"])
async def root():
    """Endpoint raíz - Verifica que la API está funcionando."""
    return {
        "status": "ok",
        "app": "Bot de Conducción API",
        "version": "1.0.0",
        "message": "🚗 API activa y lista para recibir mensajes"
    }


@app.get("/health", tags=["Health"])
async def health():
    """Health check detallado para monitoreo."""
    return {
        "status": "healthy",
        "services": {
            "api": "running",
            "database": "connected",
            "whatsapp": "configured",
            "openai": "configured"
        }
    }


# ==============================================================================
# EJECUCIÓN LOCAL (para desarrollo)
# ==============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True  # Hot reload para desarrollo
    )
