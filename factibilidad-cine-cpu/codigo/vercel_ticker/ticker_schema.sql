-- Tabla de latidos del ticker (histórico, porque Vercel Hobby solo guarda 1 h de logs)
CREATE TABLE IF NOT EXISTS latido (
  id         BIGSERIAL PRIMARY KEY,
  fuente     TEXT NOT NULL DEFAULT 'vercel-cron',
  detalle    TEXT,
  creado_en  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Solo los últimos 500 latidos importan
CREATE INDEX IF NOT EXISTS idx_latido_creado ON latido (creado_en DESC);

-- Vista rápida: ¿el ticker sigue vivo?
CREATE OR REPLACE VIEW ultimo_latido AS
SELECT fuente, creado_en, detalle
FROM latido
ORDER BY creado_en DESC
LIMIT 1;
