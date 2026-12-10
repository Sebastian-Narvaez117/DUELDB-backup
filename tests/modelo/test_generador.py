"""Pruebas de generación Jinja2 determinista — RF01; RNF04; RNF05; Feature A 1.1."""

from __future__ import annotations

from pathlib import Path

import yaml

from dueldb.modelo import generador

SALIDAS_REQUERIDAS = {
    "modelo_generado/entidades.py",
    "almacen/schema.sql",
    "almacen/repositorio.py",
}


def test_domain_yaml_y_plantillas_existen() -> None:
    """`modelo/domain.yaml` + Jinja2 son la fuente de generación. CU-01; RF01."""
    assert generador.DOMAIN_YAML.is_file()
    assert generador.DOMAIN_YAML.name == "domain.yaml"

    plantillas = {p.name for p in generador.DIRECTORIO_PLANTILLAS.glob("*.j2")}
    assert {"entidades.py.j2", "schema.sql.j2", "repositorio.py.j2"}.issubset(plantillas)

    dominio = yaml.safe_load(generador.DOMAIN_YAML.read_text(encoding="utf-8"))
    assert isinstance(dominio, dict)
    for entidad in ("Experimento", "Prueba", "Escenario", "LimitesRecursos", "MotorBD"):
        assert entidad in dominio["entidades"]


def test_renderizar_determinista() -> None:
    """Regenerar sin cambios produce salida idéntica. CU-01; RF01; RNF01."""
    primera = generador.renderizar()
    segunda = generador.renderizar()

    assert primera == segunda
    assert SALIDAS_REQUERIDAS.issubset(primera)


def test_salidas_emitidas_y_repo_crud() -> None:
    """Se emiten entidades, esquema SQLite y repos CRUD `Experimento`/`Prueba`. RF01; RNF04."""
    renderizado = generador.renderizar()

    entidades = renderizado["modelo_generado/entidades.py"]
    for clase in ("Experimento", "Prueba", "Escenario", "LimitesRecursos", "MotorBD"):
        assert f"class {clase}" in entidades

    schema = renderizado["almacen/schema.sql"]
    assert "CREATE TABLE IF NOT EXISTS experimentos" in schema
    assert "CREATE TABLE IF NOT EXISTS pruebas" in schema

    repo = renderizado["almacen/repositorio.py"]
    assert "class ExperimentoRepo" in repo
    assert "class PruebaRepo" in repo
    for metodo in ("create", "get", "list", "update", "delete"):
        assert f"def {metodo}" in repo


def test_regenerar_sin_diff_checked_in(tmp_path: Path) -> None:
    """Salida checked-in coincide con renderizado; regeneración no produce diff. CU-01."""
    renderizado = generador.renderizar()

    for relativa, contenido in renderizado.items():
        en_repo = generador.RAIZ_PAQUETE / relativa
        assert en_repo.is_file(), f"falta salida generada: {relativa}"
        assert en_repo.read_text(encoding="utf-8") == contenido

    destino = tmp_path / "dueldb"
    generador.generar(destino)
    for relativa, contenido in renderizado.items():
        assert (destino / relativa).read_text(encoding="utf-8") == contenido
