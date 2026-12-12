"""Generador Jinja2 determinista de `modelo_generado` + `almacen`; CU-01; RF01; RNF04."""

from __future__ import annotations

from pathlib import Path
from typing import Final

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

RAIZ_PAQUETE: Final = Path(__file__).resolve().parents[1]
DIRECTORIO_MODELO: Final = Path(__file__).resolve().parent
DOMAIN_YAML: Final = DIRECTORIO_MODELO / "domain.yaml"
DIRECTORIO_PLANTILLAS: Final = DIRECTORIO_MODELO / "plantillas"

# Salida relativa a `src/dueldb` -> plantilla Jinja2.
SALIDAS: Final[dict[str, str]] = {
    "modelo_generado/entidades.py": "entidades.py.j2",
    "almacen/schema.sql": "schema.sql.j2",
    "almacen/repositorio.py": "repositorio.py.j2",
}


def _entorno() -> Environment:
    return Environment(
        loader=FileSystemLoader(DIRECTORIO_PLANTILLAS),
        autoescape=False,
        undefined=StrictUndefined,
        keep_trailing_newline=True,
        trim_blocks=True,
        lstrip_blocks=True,
        newline_sequence="\n",
    )


def renderizar() -> dict[str, str]:
    """Renderiza todas las salidas sin escribir; salida determinista. CU-01; RF01."""
    contenido_yaml = DOMAIN_YAML.read_text(encoding="utf-8")
    dominio = yaml.safe_load(contenido_yaml)
    if dominio is None:
        dominio = {}
    if not isinstance(dominio, dict):
        raise ValueError("`modelo/domain.yaml` debe contener un mapa; revisar `modelo`.")

    entorno = _entorno()
    renderizado: dict[str, str] = {}
    for relativa, plantilla in SALIDAS.items():
        renderizado[relativa] = entorno.get_template(plantilla).render(**dominio)
    return renderizado


def generar(paquete_raiz: Path | str | None = None) -> dict[str, str]:
    """Regenera `modelo_generado`, `almacen`; `paquete_raiz` por defecto `src/dueldb`."""
    destino_raiz = RAIZ_PAQUETE if paquete_raiz is None else Path(paquete_raiz)
    renderizado = renderizar()

    for relativa, contenido in renderizado.items():
        destino = destino_raiz / relativa
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(contenido, encoding="utf-8")

    return renderizado


if __name__ == "__main__":  # pragma: no cover
    generar()
