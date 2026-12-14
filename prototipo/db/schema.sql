-- Generado por ~/tesis/scripts/modelo_generar.py desde modelo_datos.py. No editar a mano.
-- PostgreSQL 16. Todas las marcas temporales son TIMESTAMPTZ y se almacenan en UTC (RNF-07).

-- Planes de la plataforma con sus límites y funciones (RF-26, DE_16).
CREATE TABLE plan (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(40) NOT NULL UNIQUE,
    precio_mensual INTEGER NOT NULL CHECK (precio_mensual >= 0),
    max_activos SMALLINT NOT NULL CHECK (max_activos > 0),
    historial_dias INTEGER,
    comportamiento_historico BOOLEAN NOT NULL DEFAULT FALSE,
    configurar_senal BOOLEAN NOT NULL DEFAULT FALSE,
    alertas BOOLEAN NOT NULL DEFAULT FALSE,
    exportacion BOOLEAN NOT NULL DEFAULT FALSE,
    personalizar_pantalla BOOLEAN NOT NULL DEFAULT FALSE,
    mapa_relaciones BOOLEAN NOT NULL DEFAULT FALSE,
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Cuentas de usuarios y administradores (RF-01 a RF-05, RF-25).
CREATE TABLE usuario (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(80) NOT NULL,
    correo VARCHAR(254) NOT NULL UNIQUE,
    hash_contrasena TEXT NOT NULL,
    rol VARCHAR(15) NOT NULL DEFAULT 'usuario' CHECK (rol IN ('usuario', 'administrador')),
    plan_id INTEGER NOT NULL REFERENCES plan(id),
    estado VARCHAR(12) NOT NULL DEFAULT 'activa' CHECK (estado IN ('activa', 'suspendida')),
    ultimo_cambio_activo DATE,
    registrado_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    ultimo_acceso TIMESTAMPTZ
);

-- Historial de cambios de plan con el resultado del pago modelado (CU_06, DE_07).
CREATE TABLE cambio_plan (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuario(id) ON DELETE CASCADE,
    plan_anterior_id INTEGER NOT NULL REFERENCES plan(id),
    plan_nuevo_id INTEGER NOT NULL REFERENCES plan(id),
    resultado_pago VARCHAR(12) NOT NULL CHECK (resultado_pago IN ('aprobado', 'rechazado', 'no_aplica')),
    fecha TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Enlaces temporales para recuperar la contraseña (CU_04).
CREATE TABLE token_recuperacion (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuario(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    expira_en TIMESTAMPTZ NOT NULL,
    usado_en TIMESTAMPTZ
);

-- Sesiones iniciadas, que el servidor invalida tras el período de inactividad (RNF-01, CU_02, CU_03).
CREATE TABLE sesion (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuario(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    iniciada_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    ultima_actividad TIMESTAMPTZ NOT NULL DEFAULT now(),
    cerrada_en TIMESTAMPTZ
);

-- Catálogo de emisores, igual a la composición vigente del MSCI IPSA (CU_20, DE_13).
CREATE TABLE activo (
    id SERIAL PRIMARY KEY,
    simbolo VARCHAR(20) NOT NULL UNIQUE,
    nombre VARCHAR(120) NOT NULL,
    sector VARCHAR(60) NOT NULL,
    vigente BOOLEAN NOT NULL DEFAULT TRUE,
    ingreso DATE NOT NULL,
    salida DATE
);

-- Activos que sigue cada usuario (CU_15, DE_09).
CREATE TABLE seguimiento (
    usuario_id INTEGER NOT NULL REFERENCES usuario(id) ON DELETE CASCADE,
    activo_id INTEGER NOT NULL REFERENCES activo(id),
    desde TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (usuario_id, activo_id)
);

-- Indicador y pesos personalizados por usuario y activo (CU_16, DE_08).
CREATE TABLE configuracion_senal (
    usuario_id INTEGER NOT NULL REFERENCES usuario(id) ON DELETE CASCADE,
    activo_id INTEGER NOT NULL REFERENCES activo(id),
    indicador VARCHAR(20) NOT NULL CHECK (indicador IN ('cruce_medias', 'rsi', 'macd', 'volumen_anomalo')),
    w1 NUMERIC(3,2) NOT NULL CHECK (w1 BETWEEN 0 AND 1),
    actualizada_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (usuario_id, activo_id)
);

-- Catálogo de módulos y widgets de la pantalla principal (CU_13, CU_17).
CREATE TABLE widget (
    codigo VARCHAR(30) PRIMARY KEY,
    nombre VARCHAR(60) NOT NULL,
    por_defecto BOOLEAN NOT NULL DEFAULT FALSE
);

-- Disposición personalizada de la pantalla principal de un suscriptor Pro (CU_17, DE_09).
CREATE TABLE disposicion_pantalla (
    usuario_id INTEGER PRIMARY KEY REFERENCES usuario(id) ON DELETE CASCADE,
    distribucion JSONB NOT NULL,
    actualizada_en TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Alertas de un suscriptor Pro sobre un activo seguido (CU_18, DE_10).
CREATE TABLE alerta (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuario(id) ON DELETE CASCADE,
    activo_id INTEGER NOT NULL REFERENCES activo(id),
    condicion VARCHAR(15) NOT NULL CHECK (condicion IN ('noticia', 'cambio_signo')),
    activa BOOLEAN NOT NULL DEFAULT TRUE,
    creada_en TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Fuentes de noticias definidas en la configuración (DE_12).
CREATE TABLE fuente (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(80) NOT NULL,
    url TEXT NOT NULL,
    tipo VARCHAR(16) NOT NULL CHECK (tipo IN ('rss', 'scraping', 'busqueda_emisor')),
    frecuencia_min SMALLINT NOT NULL DEFAULT 30 CHECK (frecuencia_min > 0),
    activa BOOLEAN NOT NULL DEFAULT TRUE
);

-- Hecho noticioso que agrupa las noticias de distintas fuentes, para contarlo una sola vez (RF-19).
CREATE TABLE evento (
    id SERIAL PRIMARY KEY,
    primera_publicacion TIMESTAMPTZ NOT NULL
);

-- Factores globales definidos en la configuración (DE_15).
CREATE TABLE factor_global (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(40) NOT NULL UNIQUE,
    terminos TEXT[] NOT NULL
);

-- Noticias obtenidas (CU_22, DE_04).
CREATE TABLE noticia (
    id SERIAL PRIMARY KEY,
    fuente_id INTEGER NOT NULL REFERENCES fuente(id),
    evento_id INTEGER NOT NULL REFERENCES evento(id),
    titulo TEXT NOT NULL,
    cuerpo TEXT,
    url TEXT NOT NULL UNIQUE,
    publicada_en TIMESTAMPTZ NOT NULL,
    obtenida_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    factor_id INTEGER REFERENCES factor_global(id)
);

-- Señal informativa diaria por activo, con la configuración por defecto o la de un usuario (CU_25, IS_04, RNF-08).
CREATE TABLE senal (
    id SERIAL PRIMARY KEY,
    activo_id INTEGER NOT NULL REFERENCES activo(id),
    fecha DATE NOT NULL,
    usuario_id INTEGER REFERENCES usuario(id) ON DELETE CASCADE,
    indicador VARCHAR(20) NOT NULL CHECK (indicador IN ('cruce_medias', 'rsi', 'macd', 'volumen_anomalo')),
    w1 NUMERIC(3,2) NOT NULL CHECK (w1 BETWEEN 0 AND 1),
    sentimiento NUMERIC(5,4) NOT NULL CHECK (sentimiento BETWEEN -1 AND 1),
    tecnico NUMERIC(5,4) NOT NULL CHECK (tecnico BETWEEN -1 AND 1),
    valor NUMERIC(5,4) NOT NULL CHECK (valor BETWEEN -1 AND 1),
    n_eventos SMALLINT NOT NULL DEFAULT 0,
    calculada_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE NULLS NOT DISTINCT (activo_id, fecha, usuario_id)
);

-- Notificaciones generadas por las alertas (IS_07).
CREATE TABLE notificacion (
    id SERIAL PRIMARY KEY,
    alerta_id INTEGER NOT NULL REFERENCES alerta(id) ON DELETE CASCADE,
    noticia_id INTEGER REFERENCES noticia(id) ON DELETE SET NULL,
    senal_id INTEGER REFERENCES senal(id) ON DELETE SET NULL,
    fecha TIMESTAMPTZ NOT NULL DEFAULT now(),
    leida BOOLEAN NOT NULL DEFAULT FALSE
);

-- Registro de las acciones del Administrador (CU_29, CU_30, CU_31).
CREATE TABLE auditoria (
    id SERIAL PRIMARY KEY,
    administrador_id INTEGER REFERENCES usuario(id) ON DELETE SET NULL,
    accion VARCHAR(40) NOT NULL,
    entidad VARCHAR(30) NOT NULL,
    entidad_id INTEGER NOT NULL,
    motivo TEXT,
    fecha TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Nombres con que cada empresa aparece en la prensa (CU_20, CU_23, DE_14).
CREATE TABLE alias (
    id SERIAL PRIMARY KEY,
    activo_id INTEGER NOT NULL REFERENCES activo(id) ON DELETE CASCADE,
    texto VARCHAR(120) NOT NULL,
    tipo VARCHAR(16) NOT NULL CHECK (tipo IN ('nombre_legal', 'nombre_anterior', 'nemotecnico', 'sigla', 'marca')),
    origen VARCHAR(14) NOT NULL CHECK (origen IN ('catalogo', 'configuracion')),
    UNIQUE (activo_id, texto)
);

-- Serie diaria de precios de cada activo (CU_21, DE_01).
CREATE TABLE precio_diario (
    activo_id INTEGER NOT NULL REFERENCES activo(id),
    fecha DATE NOT NULL,
    apertura NUMERIC(14,4) NOT NULL,
    maximo NUMERIC(14,4) NOT NULL,
    minimo NUMERIC(14,4) NOT NULL,
    cierre NUMERIC(14,4) NOT NULL CHECK (cierre > 0),
    volumen BIGINT NOT NULL CHECK (volumen >= 0),
    obtenido_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (activo_id, fecha),
    CHECK (maximo >= GREATEST(apertura, cierre, minimo) AND minimo <= LEAST(apertura, cierre))
);

-- Índices, monedas, materias primas e indicadores macroeconómicos (DE_02, DE_03).
CREATE TABLE referencia (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(12) NOT NULL UNIQUE,
    nombre VARCHAR(60) NOT NULL,
    unidad VARCHAR(20) NOT NULL,
    grupo VARCHAR(14) NOT NULL CHECK (grupo IN ('indice', 'divisa', 'materia_prima', 'macro')),
    fuente VARCHAR(40) NOT NULL,
    panel BOOLEAN NOT NULL DEFAULT FALSE
);

-- Serie de valores de cada referencia.
CREATE TABLE valor_referencia (
    referencia_id INTEGER NOT NULL REFERENCES referencia(id),
    fecha DATE NOT NULL,
    valor NUMERIC(16,4) NOT NULL,
    PRIMARY KEY (referencia_id, fecha)
);

-- Sectores expuestos a cada factor global.
CREATE TABLE factor_sector (
    factor_id INTEGER NOT NULL REFERENCES factor_global(id) ON DELETE CASCADE,
    sector VARCHAR(60) NOT NULL,
    PRIMARY KEY (factor_id, sector)
);

-- Versiones de los modelos de clasificación y del LLM (RNF-08).
CREATE TABLE modelo (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(80) NOT NULL,
    version VARCHAR(20) NOT NULL,
    tipo VARCHAR(12) NOT NULL CHECK (tipo IN ('clasificador', 'llm')),
    licencia VARCHAR(40) NOT NULL,
    en_produccion BOOLEAN NOT NULL DEFAULT FALSE,
    registrado_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (nombre, version)
);

-- Par noticia-activo con su clasificación de relevancia y sentimiento (CU_23, CU_24).
CREATE TABLE noticia_activo (
    noticia_id INTEGER NOT NULL REFERENCES noticia(id) ON DELETE CASCADE,
    activo_id INTEGER NOT NULL REFERENCES activo(id),
    jornada DATE NOT NULL,
    estado VARCHAR(12) NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente', 'clasificada')),
    clase VARCHAR(14) CHECK (clase IN ('no_relevante', 'positiva', 'negativa', 'neutra')),
    probabilidad NUMERIC(5,4) CHECK (probabilidad BETWEEN 0 AND 1),
    modelo_id INTEGER REFERENCES modelo(id),
    PRIMARY KEY (noticia_id, activo_id)
);

-- Registro de cada ejecución de los procesos programados (CU_29, IS_11).
CREATE TABLE ejecucion (
    id SERIAL PRIMARY KEY,
    proceso VARCHAR(20) NOT NULL CHECK (proceso IN ('catalogo', 'precios', 'noticias', 'clasificacion', 'senal', 'propiedad', 'apariciones', 'propuestas')),
    fuente_id INTEGER REFERENCES fuente(id),
    inicio TIMESTAMPTZ NOT NULL,
    fin TIMESTAMPTZ,
    estado VARCHAR(10) NOT NULL CHECK (estado IN ('ok', 'parcial', 'error')),
    elementos INTEGER NOT NULL DEFAULT 0,
    detalle TEXT
);

-- Empresas del mapa de relaciones, estén o no en el catálogo (CU_14).
CREATE TABLE empresa (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(160) NOT NULL,
    lei CHAR(20) UNIQUE,
    activo_id INTEGER UNIQUE REFERENCES activo(id)
);

-- Memorias anuales usadas para proponer relaciones (CU_28, DE_19).
CREATE TABLE documento (
    id SERIAL PRIMARY KEY,
    empresa_id INTEGER NOT NULL REFERENCES empresa(id),
    anio SMALLINT NOT NULL,
    url TEXT NOT NULL,
    procesado_en TIMESTAMPTZ,
    UNIQUE (empresa_id, anio)
);

-- Relaciones entre empresas con su respaldo y su revisión (CU_26 a CU_28, CU_32, DE_17, DE_20).
CREATE TABLE relacion (
    id SERIAL PRIMARY KEY,
    origen_id INTEGER NOT NULL REFERENCES empresa(id),
    destino_id INTEGER NOT NULL REFERENCES empresa(id) CHECK (destino_id <> origen_id),
    tipo VARCHAR(20) NOT NULL CHECK (tipo IN ('controlador', 'filial', 'grupo_economico', 'proveedor', 'cliente', 'competidor', 'aparicion_conjunta')),
    fuente VARCHAR(10) NOT NULL CHECK (fuente IN ('cmf', 'gleif', 'noticias', 'llm')),
    respaldo TEXT NOT NULL,
    documento_id INTEGER REFERENCES documento(id),
    estado VARCHAR(12) NOT NULL DEFAULT 'publicada' CHECK (estado IN ('propuesta', 'publicada', 'rechazada', 'retirada')),
    tipo_propuesto VARCHAR(20),
    decidida_por INTEGER REFERENCES usuario(id) ON DELETE SET NULL,
    decidida_en TIMESTAMPTZ,
    actualizada_en TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX ON sesion (usuario_id);
CREATE INDEX ON noticia (publicada_en DESC);
CREATE INDEX ON noticia_activo (activo_id, jornada);
CREATE INDEX ON senal (activo_id, fecha DESC);
CREATE INDEX ON ejecucion (proceso, inicio DESC);
CREATE INDEX ON relacion (origen_id, estado);

-- Datos de referencia mínimos (configuración por defecto, RF-13, RF-26)
INSERT INTO plan (nombre, precio_mensual, max_activos, historial_dias, comportamiento_historico, configurar_senal, alertas, exportacion, personalizar_pantalla, mapa_relaciones) VALUES
    ('Gratuito', 0, 1, 14, FALSE, FALSE, FALSE, FALSE, FALSE, FALSE),
    ('Normal', 5000, 10, 365, TRUE, TRUE, FALSE, FALSE, FALSE, FALSE),
    ('Pro', 8000, 20, NULL, TRUE, TRUE, TRUE, TRUE, TRUE, TRUE);
INSERT INTO widget (codigo, nombre, por_defecto) VALUES
    ('grafico', 'Gráfico y señal', TRUE), ('noticias', 'Noticias', TRUE), ('referencias', 'Referencias', TRUE),
    ('cotizacion', 'Cotización del activo', FALSE), ('seguimiento', 'Lista de seguimiento', FALSE),
    ('comparacion', 'Comparación de activos', FALSE), ('mapa_calor', 'Mapa de calor del catálogo', FALSE),
    ('macro', 'Indicadores macroeconómicos', FALSE), ('alertas', 'Alertas recientes', FALSE);
INSERT INTO referencia (codigo, nombre, unidad, grupo, fuente, panel) VALUES
    ('IPSA', 'MSCI IPSA', 'puntos', 'indice', 'proveedor de mercado', TRUE), ('SP500', 'S&P 500', 'puntos', 'indice', 'proveedor de mercado', TRUE),
    ('USDCLP', 'Dólar observado', 'CLP', 'divisa', 'Banco Central', TRUE), ('COBRE', 'Cobre', 'USD/lb', 'materia_prima', 'proveedor de mercado', TRUE),
    ('UF', 'Unidad de fomento', 'CLP', 'divisa', 'CMF', TRUE), ('IPC', 'IPC mensual', '%', 'macro', 'Banco Central', FALSE),
    ('TPM', 'Tasa de política monetaria', '%', 'macro', 'Banco Central', FALSE),
    ('NASDAQ', 'Nasdaq Composite', 'puntos', 'indice', 'proveedor de mercado', TRUE), ('DOWJONES', 'Dow Jones', 'puntos', 'indice', 'proveedor de mercado', TRUE),
    ('BOVESPA', 'Bovespa', 'puntos', 'indice', 'proveedor de mercado', TRUE), ('EURCLP', 'Euro', 'CLP', 'divisa', 'Banco Central', TRUE),
    ('ORO', 'Oro', 'USD/oz', 'materia_prima', 'proveedor de mercado', TRUE), ('BRENT', 'Petróleo Brent', 'USD/bbl', 'materia_prima', 'proveedor de mercado', TRUE);
