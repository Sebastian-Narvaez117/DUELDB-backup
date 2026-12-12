-- Código generado por `dueldb.modelo.generador`; no editar a mano.
-- Feature A `esqueleto-cli-config`; CU-01; RF01; RNF04; D6; D7; RN09.
-- `Experimento`, `Prueba`, `Escenario`, `LimitesRecursos`, `MotorBD`.
-- `Escenario` reducido; no se inventan campos.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS experimentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    datos JSON NOT NULL CHECK (json_valid(datos))
);

CREATE TABLE IF NOT EXISTS pruebas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    experimento_id INTEGER NOT NULL REFERENCES experimentos(id) ON DELETE RESTRICT,
    datos JSON NOT NULL CHECK (json_valid(datos))
);

CREATE INDEX IF NOT EXISTS pruebas_experimento_id_idx ON pruebas (experimento_id);

-- RN09: `Prueba` vinculada bloquea `update` de `Experimento`. Defensa SQLite.
CREATE TRIGGER IF NOT EXISTS experimentos_rn09_before_update
BEFORE UPDATE ON experimentos
FOR EACH ROW
WHEN EXISTS (SELECT 1 FROM pruebas WHERE experimento_id = OLD.id)
BEGIN
    SELECT RAISE(ABORT, 'RN09: experimento con pruebas no se puede modificar');
END;

-- RN09: `Prueba` vinculada bloquea `delete` de `Experimento`. Defensa SQLite.
CREATE TRIGGER IF NOT EXISTS experimentos_rn09_before_delete
BEFORE DELETE ON experimentos
FOR EACH ROW
WHEN EXISTS (SELECT 1 FROM pruebas WHERE experimento_id = OLD.id)
BEGIN
    SELECT RAISE(ABORT, 'RN09: experimento con pruebas no se puede eliminar');
END;
