-- ============================================================================
-- Migración: rekeyframear() — enlaza intermedios huérfanos con su keyframe
-- Ejecutar en Supabase SQL Editor (idempotente).
-- ============================================================================
-- El guionista crea keyframes e intermedios en batch, pero si el guionista
-- corre ANTES de que el keyframe se haya renderizado, los intermedios quedan
-- con keyframe_id NULL. El worker los trata como texto→imagen (sin deriva de
-- identidad), lo que rompe el stop-motion. Esta función los re-engancha en
-- cuanto el keyframe (primer cuadro de su bloque de 8) está 'listo'.
-- ============================================================================

CREATE OR REPLACE FUNCTION rekeyframear()
RETURNS INT AS $$
DECLARE
  n INT := 0;
BEGIN
  UPDATE fotogramas i
  SET keyframe_id = k.id
  FROM fotogramas k
  WHERE i.escena = k.escena
    AND k.es_keyframe
    AND k.estado = 'listo'
    AND k.cuadro = (i.cuadro / 8) * 8
    AND i.keyframe_id IS NULL
    AND i.es_keyframe = false;
  GET DIAGNOSTICS n = ROW_COUNT;
  RETURN n;
END;
$$ LANGUAGE plpgsql;
