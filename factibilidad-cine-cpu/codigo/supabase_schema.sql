-- ============================================================================
-- FÁBRICA STOP-MOTION · Esquema Supabase corregido
-- Ejecutar en el SQL Editor de Supabase. Idempotente (se puede correr 2 veces).
-- ============================================================================
-- Correcciones frente al SQL original del informe:
--  1) Trigger que re-sella actualizado_en: sin él, un reintento de un cuadro
--     que ya estaba 'procesando' hace que la condición
--     actualizado_en < NOW() - INTERVAL '15 minutes' siga siendo cierta y
--     la función devuelva el MISMO cuadro en bucle al mismo worker.
--  2) UNIQUE(escena, cuadro) + ON CONFLICT en el guionista (ver guionista.py).
--  3) Columnas nuevas: intentos, error_msg, keyframe_id y duracion (ver abajo).
-- ============================================================================

CREATE TABLE IF NOT EXISTS fotogramas (
  id              BIGSERIAL PRIMARY KEY,
  escena          INT  NOT NULL,
  cuadro          INT  NOT NULL,

  -- Pipeline por keyframes (recomendado): el cuadro intermedio se genera
  -- a partir de la imagen del keyframe anterior (img2img) para conservar
  -- la identidad del personaje entre cuadros.
  keyframe_id     BIGINT REFERENCES fotogramas(id) ON DELETE SET NULL,
  es_keyframe     BOOLEAN DEFAULT TRUE,
  fuerza_img2img  REAL    DEFAULT 0.55,   -- 0..1 (denoise strength para img2img)

  prompt          TEXT   NOT NULL,
  seed            BIGINT NOT NULL,

  estado          TEXT   NOT NULL DEFAULT 'pendiente'
                  CHECK (estado IN ('pendiente','procesando','listo','error')),
  worker_id       TEXT,
  intentos        INT    NOT NULL DEFAULT 0,
  error_msg       TEXT,
  url_imagen      TEXT,

  -- Métricas: sin esto no hay forma de planificar la fábrica
  duracion_seg    REAL,

  actualizado_en  TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(escena, cuadro)
);

CREATE INDEX IF NOT EXISTS idx_fotogramas_pendientes
  ON fotogramas (estado, escena, cuadro);

-- ---------------------------------------------------------------------------
-- FUNCIÓN ATÓMICA (corregida)
-- Bloquea la fila con FOR UPDATE SKIP LOCKED: 20 workers no repiten cuadro.
-- Con reintentos: los cuadros que fallan 3 veces no vuelven a la cola.
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION asignar_siguiente_cuadro(p_worker_id TEXT)
RETURNS TABLE (
  id BIGINT, escena INT, cuadro INT, keyframe_id BIGINT, es_keyframe BOOLEAN,
  fuerza_img2img REAL, prompt TEXT, seed BIGINT, estado TEXT, worker_id TEXT,
  intentos INT, error_msg TEXT, url_imagen TEXT, duracion_seg REAL,
  actualizado_en TIMESTAMPTZ, url_keyframe TEXT
) AS $$
DECLARE
  v_id BIGINT;
BEGIN
  -- 1) Reclamar la fila (atomicidad: FOR UPDATE SKIP LOCKED)
  SELECT f.id INTO v_id
  FROM fotogramas f
  WHERE (f.estado = 'pendiente')
     OR (f.estado = 'procesando'
         AND f.actualizado_en < NOW() - INTERVAL '15 minutes'
         AND f.intentos < 3)
  ORDER BY f.escena ASC, f.cuadro ASC
  FOR UPDATE SKIP LOCKED
  LIMIT 1;

  IF v_id IS NULL THEN
    RETURN;
  END IF;

  -- 2) Marcar como en proceso
  UPDATE fotogramas f
  SET estado    = 'procesando',
      worker_id = p_worker_id,
      intentos  = f.intentos + 1
  WHERE f.id = v_id;

  -- 3) Devolver la fila + la URL del keyframe de referencia (para img2img)
  RETURN QUERY
  SELECT f.id, f.escena, f.cuadro, f.keyframe_id, f.es_keyframe,
         f.fuerza_img2img, f.prompt, f.seed, f.estado, f.worker_id,
         f.intentos, f.error_msg, f.url_imagen, f.duracion_seg,
         f.actualizado_en, k.url_imagen AS url_keyframe
  FROM fotogramas f
  LEFT JOIN fotogramas k ON k.id = f.keyframe_id
  WHERE f.id = v_id;
END;
$$ LANGUAGE plpgsql;

-- ---------------------------------------------------------------------------
-- TRIGGER: garantizar que actualizado_en siempre se re-sella
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION _touch_actualizado_en() RETURNS TRIGGER AS $$
BEGIN
  NEW.actualizado_en := NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_touch_fotogramas ON fotogramas;
CREATE TRIGGER trg_touch_fotogramas
  BEFORE UPDATE ON fotogramas
  FOR EACH ROW EXECUTE FUNCTION _touch_actualizado_en();

-- ---------------------------------------------------------------------------
-- Worker: reportar error (que el orquestador expone en /error-tarea)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION reportar_error(p_id BIGINT, p_error TEXT)
RETURNS void AS $$
BEGIN
  UPDATE fotogramas
  SET estado    = CASE WHEN intentos >= 3 THEN 'error' ELSE 'pendiente' END,
      error_msg = p_error
  WHERE id = p_id;
END;
$$ LANGUAGE plpgsql;

-- ---------------------------------------------------------------------------
-- Vista de progreso (útil para el dashboard)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW progreso AS
SELECT estado, COUNT(*) AS cuadros,
       ROUND(AVG(duracion_seg)::numeric, 1) AS seg_promedio
FROM fotogramas
GROUP BY estado;
