-- Esquema de la base local (§7.2 de la especificación, ajustado a lo construido).
-- Regla D-5: lo que depende del tiempo lleva `periodo` (oferta académica) o `lote`
-- (captura de vacantes) en su clave; una corrida nueva nunca borra la anterior.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS asignatura (
    codigo            TEXT NOT NULL,
    periodo           TEXT NOT NULL,          -- plan vigente en ese periodo (malla + SIA)
    nombre            TEXT NOT NULL,
    creditos          INTEGER NOT NULL CHECK (creditos > 0),
    tipologia         TEXT NOT NULL,
    agrupacion        TEXT,
    componente        TEXT,
    obligatoria       INTEGER NOT NULL CHECK (obligatoria IN (0,1)),
    semestre_sugerido INTEGER,
    requisito_avance  TEXT,
    en_malla          INTEGER NOT NULL,
    en_sia            INTEGER NOT NULL,
    plan_codigo       TEXT NOT NULL,
    PRIMARY KEY (codigo, periodo)
);

-- Prerrequisitos como condiciones "k de estas asignaturas" (D16).
CREATE TABLE IF NOT EXISTS prerrequisito (
    asignatura_codigo TEXT NOT NULL,
    periodo           TEXT NOT NULL,
    condicion         INTEGER NOT NULL,
    tipo              TEXT NOT NULL,          -- M: antes; E/O/Y: antes o a la vez
    k                 INTEGER NOT NULL,
    prereq_codigo     TEXT NOT NULL,
    fuente            TEXT NOT NULL,          -- sia | malla
    PRIMARY KEY (asignatura_codigo, periodo, condicion, prereq_codigo)
);

CREATE TABLE IF NOT EXISTS contenido (
    asignatura_codigo TEXT NOT NULL,
    periodo           TEXT NOT NULL,
    texto             TEXT NOT NULL,
    programada        INTEGER NOT NULL,
    fecha_captura     TEXT NOT NULL,
    PRIMARY KEY (asignatura_codigo, periodo)
);

CREATE TABLE IF NOT EXISTS grupo (
    asignatura_codigo TEXT NOT NULL,
    periodo           TEXT NOT NULL,
    numero            TEXT NOT NULL,
    etiqueta          TEXT,
    docente           TEXT,
    cupos_disponibles INTEGER,
    habilitado        INTEGER NOT NULL,
    motivo            TEXT,
    fecha_captura     TEXT NOT NULL,
    PRIMARY KEY (asignatura_codigo, periodo, numero)
);

CREATE TABLE IF NOT EXISTS bloque_horario (
    asignatura_codigo TEXT NOT NULL,
    periodo           TEXT NOT NULL,
    numero            TEXT NOT NULL,
    dia               INTEGER NOT NULL CHECK (dia BETWEEN 1 AND 7),
    hora_inicio       INTEGER NOT NULL,        -- minutos desde 00:00
    hora_fin          INTEGER NOT NULL,
    CHECK (hora_fin > hora_inicio),
    PRIMARY KEY (asignatura_codigo, periodo, numero, dia, hora_inicio),
    FOREIGN KEY (asignatura_codigo, periodo, numero) REFERENCES grupo (asignatura_codigo, periodo, numero)
);

CREATE TABLE IF NOT EXISTS rol (nombre TEXT PRIMARY KEY);

CREATE TABLE IF NOT EXISTS competencia (          -- conceptos (nivel 1 del catálogo, D14)
    nombre        TEXT NOT NULL,
    version       TEXT NOT NULL,                   -- versión de conceptos.yaml
    etiqueta      TEXT NOT NULL,
    area          TEXT,
    curricular    INTEGER NOT NULL,
    descripcion   TEXT,
    PRIMARY KEY (nombre, version)
);

CREATE TABLE IF NOT EXISTS herramienta (         -- nivel 2 del catálogo
    nombre        TEXT NOT NULL,
    version       TEXT NOT NULL,
    etiqueta      TEXT NOT NULL,
    concepto      TEXT NOT NULL,
    PRIMARY KEY (nombre, version)
);

CREATE TABLE IF NOT EXISTS vacante (
    vid           TEXT NOT NULL,
    lote          TEXT NOT NULL,
    fuente        TEXT NOT NULL,
    url           TEXT,
    titulo_raw    TEXT,
    rol           TEXT,
    texto         TEXT NOT NULL,
    hash_texto    TEXT NOT NULL,
    fecha_captura TEXT NOT NULL,
    split         TEXT NOT NULL CHECK (split IN ('train','test')),
    PRIMARY KEY (vid, lote)
);

CREATE TABLE IF NOT EXISTS vacante_competencia (
    vid           TEXT NOT NULL,
    lote          TEXT NOT NULL,
    competencia   TEXT NOT NULL,
    origen        TEXT NOT NULL CHECK (origen IN ('gemini','manual','referencia_revisada','modelo','patrones')),
    PRIMARY KEY (vid, lote, competencia, origen)
);

CREATE TABLE IF NOT EXISTS rol_competencia (
    rol           TEXT NOT NULL,
    competencia   TEXT NOT NULL,
    lote          TEXT NOT NULL,
    n_vacantes    INTEGER NOT NULL,
    total_rol     INTEGER NOT NULL,
    frecuencia    REAL NOT NULL,
    peso          REAL NOT NULL,
    PRIMARY KEY (rol, competencia, lote)
);

CREATE TABLE IF NOT EXISTS asignatura_competencia (
    asignatura_codigo TEXT NOT NULL,
    competencia       TEXT NOT NULL,
    periodo           TEXT NOT NULL,
    score             REAL NOT NULL,
    cubre             INTEGER NOT NULL CHECK (cubre IN (0,1)),
    PRIMARY KEY (asignatura_codigo, competencia, periodo)
);

CREATE TABLE IF NOT EXISTS corrida (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    periodo            TEXT NOT NULL,
    lote               TEXT NOT NULL,
    etapas             TEXT NOT NULL,
    fecha_inicio       TEXT NOT NULL,
    fecha_fin          TEXT,
    version_catalogo   TEXT,
    version_modelo     TEXT,
    version_plan       TEXT,
    n_vacantes         INTEGER,
    f1_micro           REAL,
    umbral_decision    REAL,
    umbral_similitud   REAL,
    notas              TEXT
);
