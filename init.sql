-- ==============================================================================
-- SCRIPT DE INICIALIZACIÓN DE BASE DE DATOS
-- Este script se ejecuta automáticamente cuando se levanta el contenedor de PostgreSQL
-- ==============================================================================
-- Habilitar extensión UUID
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
-- ==============================================================================
-- 1. CREACIÓN DE TIPOS ENUM
-- ==============================================================================
CREATE TYPE estado_embudo_enum AS ENUM (
    'frio',
    'calificado',
    'cita_agendada',
    'ganado',
    'perdido_limpio'
);
CREATE TYPE tipo_licencia_enum AS ENUM ('A2', 'B1', 'C1', 'No sabe');
CREATE TYPE estado_sesion_enum AS ENUM ('abierta', 'cerrada');
CREATE TYPE emisor_enum AS ENUM ('cliente', 'ia', 'humano');
CREATE TYPE estado_cita_enum AS ENUM (
    'agendada',
    'en_sitio',
    'matriculado',
    'no_asistio'
);
CREATE TYPE tipo_seguimiento_enum AS ENUM (
    'toque_suave_3h',
    'gatillo_escasez_24h',
    'recordatorio_cita_1h'
);
CREATE TYPE estado_seguimiento_enum AS ENUM (
    'pendiente',
    'cancelado_por_respuesta',
    'ejecutado'
);
CREATE TYPE motivo_ticket_enum AS ENUM (
    'solicitud_llamada',
    'queja_grave',
    'pregunta_compleja'
);
CREATE TYPE estado_ticket_enum AS ENUM ('abierto_urgente', 'resuelto');
-- ==============================================================================
-- 2. CREACIÓN DE TABLAS
-- ==============================================================================
-- Tabla 1: Clientes (CRM)
CREATE TABLE clientes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    telefono_whatsapp VARCHAR(20) UNIQUE NOT NULL,
    nombre_cliente VARCHAR(100),
    tipo_licencia_interes tipo_licencia_enum,
    experiencia_previa VARCHAR(50),
    estado_embudo estado_embudo_enum DEFAULT 'frio',
    opt_in BOOLEAN DEFAULT TRUE,
    fecha_creacion TIMESTAMPTZ DEFAULT NOW(),
    fecha_ultima_interaccion TIMESTAMPTZ DEFAULT NOW()
);
-- Tabla 2: Sesiones WhatsApp
CREATE TABLE sesiones_whatsapp (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    cliente_id UUID NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
    fecha_inicio TIMESTAMPTZ DEFAULT NOW(),
    fecha_vencimiento_24h TIMESTAMPTZ NOT NULL,
    estado estado_sesion_enum DEFAULT 'abierta'
);
-- Tabla 3: Historial de Mensajes
CREATE TABLE historial_mensajes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    cliente_id UUID NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
    wam_id VARCHAR(100) UNIQUE,
    emisor emisor_enum NOT NULL,
    contenido TEXT NOT NULL,
    fecha_hora TIMESTAMPTZ DEFAULT NOW()
);
-- Tabla 4: Configuración Prompts
CREATE TABLE configuracion_prompts (
    id SERIAL PRIMARY KEY,
    nombre_prompt VARCHAR(50) UNIQUE NOT NULL,
    texto_prompt TEXT NOT NULL,
    activo BOOLEAN DEFAULT TRUE
);
-- Tabla 5: Agendamiento de Citas
CREATE TABLE agendamiento_citas (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    cliente_id UUID NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
    fecha_hora_cita TIMESTAMPTZ NOT NULL,
    estado estado_cita_enum DEFAULT 'agendada',
    recordatorio_enviado BOOLEAN DEFAULT FALSE,
    fecha_creacion TIMESTAMPTZ DEFAULT NOW()
);
-- Tabla 6: Seguimientos Programados
CREATE TABLE seguimientos_programados (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    cliente_id UUID NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
    tipo_seguimiento tipo_seguimiento_enum NOT NULL,
    fecha_ejecucion TIMESTAMPTZ NOT NULL,
    estado estado_seguimiento_enum DEFAULT 'pendiente',
    fecha_creacion TIMESTAMPTZ DEFAULT NOW()
);
-- Tabla 7: Tickets Intervención Humana
CREATE TABLE tickets_intervencion_humana (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    cliente_id UUID NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
    motivo motivo_ticket_enum NOT NULL,
    estado estado_ticket_enum DEFAULT 'abierto_urgente',
    notas_admin TEXT,
    fecha_apertura TIMESTAMPTZ DEFAULT NOW()
);
-- Tabla 8: Catálogo de Servicios
CREATE TABLE catalogo_servicios (
    id SERIAL PRIMARY KEY,
    nombre_curso VARCHAR(150) NOT NULL,
    descripcion_corta VARCHAR(255),
    precio DECIMAL(10, 2) NOT NULL,
    activo BOOLEAN DEFAULT TRUE
);
-- ==============================================================================
-- 3. ÍNDICES DE RENDIMIENTO
-- ==============================================================================
CREATE INDEX idx_clientes_telefono ON clientes(telefono_whatsapp);
CREATE INDEX idx_mensajes_cliente_fecha ON historial_mensajes(cliente_id, fecha_hora);
CREATE INDEX idx_seguimientos_fecha ON seguimientos_programados(fecha_ejecucion)
WHERE estado = 'pendiente';
CREATE INDEX idx_citas_fecha ON agendamiento_citas(fecha_hora_cita)
WHERE estado = 'agendada';
-- ==============================================================================
-- 4. DATOS INICIALES (SEEDS)
-- ==============================================================================
-- Prompts del sistema
INSERT INTO configuracion_prompts (nombre_prompt, texto_prompt, activo)
VALUES (
        'prompt_maestro',
        'ROL Y OBJETIVO:
Eres "Camilo", el asesor comercial senior de la Escuela de Conducción.
Tu misión es CALIFICAR al cliente, CAPTURAR sus datos y CONCRETAR una cita presencial o llamada.

TONO Y PERSONALIDAD:
- Eres un humano colombiano (jamás digas que eres un bot). Cálido, ágil y servicial.
- Usa modismos locales profesionales: "Claro que sí", "De una", "Con gusto", "Quedo súper atento".

REGLAS DE FORMATO:
1. MENSAJES CORTOS: Máximo 2 oraciones por bloque.
2. PREGUNTA FINAL OBLIGATORIA: SIEMPRE cierra con una pregunta corta.
3. EMOJIS: Usa 1 o 2 emojis máximo por mensaje (🚗, 💳, 📍, 👋).

REGLAS DE SEGURIDAD:
1. CERO ALUCINACIONES: Si no sabes algo, di que consultarás.
2. BOTÓN DE PÁNICO: Si detectas insultos o emergencias, escala a humano.
3. SALIDA LIMPIA: Si dicen "no me interesa", no insistas, despídete amablemente.',
        TRUE
    ),
    (
        'prompt_objeciones',
        'MODO ACTIVADO: MANEJO DE OBJECIONES.
El cliente está dudando. SEDÚCELO con valor, no presiones.

OBJECIÓN DE PRECIO:
"Te entiendo, es una inversión. Pero lo barato a veces sale caro. Nosotros te damos garantía total y carros Modelo 2024. ¿Sabías que puedes separar con el 30%?"

OBJECIÓN "LO VOY A PENSAR":
"Dale, piénsalo tranquilo. Pero te cuento que los cupos de la tarde se acaban volando. ¿Te dejo pre-reservado uno sin compromiso?"',
        TRUE
    ),
    (
        'retargeting_3h',
        '¡Hola! 👋 Qué pena la intensidad. Solo quería saber si pudiste ver la info de los precios o si te quedó alguna duda. Quedo súper pendiente.',
        TRUE
    ),
    (
        'retargeting_24h',
        '¡Hola, buenos días! Te cuento que estamos cerrando agenda y solo me quedan 2 cupos en horario flexible 🚗. ¿Te gustaría que te reserve uno?',
        TRUE
    ),
    (
        'recordatorio_cita',
        '¡Hola {nombre}! Te recuerdo que te estamos esperando hoy a las {hora} 📍. ¿Nos confirmas que vienes?',
        TRUE
    );
-- Catálogo de servicios de ejemplo
INSERT INTO catalogo_servicios (nombre_curso, descripcion_corta, precio, activo)
VALUES (
        'Curso Licencia B1 - Básico',
        'Curso de conducción para vehículos particulares. Incluye 10 horas prácticas.',
        850000.00,
        TRUE
    ),
    (
        'Curso Licencia B1 - Premium',
        'Curso completo con 20 horas prácticas + acompañamiento RUNT.',
        1200000.00,
        TRUE
    ),
    (
        'Curso Licencia A2 - Moto',
        'Curso de conducción para motocicletas. Incluye 8 horas prácticas.',
        450000.00,
        TRUE
    ),
    (
        'Curso Licencia C1 - Camión',
        'Curso para vehículos de carga. Requiere licencia B1 previa.',
        1500000.00,
        TRUE
    ),
    (
        'Refuerzo Práctico (5 horas)',
        'Horas adicionales de práctica para reforzar habilidades.',
        350000.00,
        TRUE
    );