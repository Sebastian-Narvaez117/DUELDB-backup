"""CLI `dueldb` — CU-01; RF01; RNF04; RNF05; Feature A."""

from __future__ import annotations

from pathlib import Path

import click
import yaml
from pydantic import ValidationError

from dueldb.configuracion import (
    CAMPO_ARCHIVO,
    cargar_experimento_desde_yaml,
    renderizar_errores_validacion,
    renderizar_error_archivo,
    renderizar_error_codificacion,
    renderizar_error_yaml,
    renderizar_plan,
)


@click.group(name="dueldb")
def cli() -> None:
    """DuelDB — experimentos reproducibles; Feature A `esqueleto-cli-config`."""


@cli.command(name="validate")
@click.argument("experimento_yaml", required=False, metavar="experimento.yaml")
def validate(experimento_yaml: str | None) -> None:
    """Valida un `Experimento` YAML y muestra el plan, sin persistir. CU-01; RF01; RNF04."""
    if experimento_yaml is None:
        raise click.ClickException(f"{CAMPO_ARCHIVO} + campo obligatorio ausente") from None

    archivo = Path(experimento_yaml)

    try:
        experimento = cargar_experimento_desde_yaml(archivo)
    except ValidationError as exc:
        raise click.ClickException("\n".join(renderizar_errores_validacion(exc))) from None
    except yaml.YAMLError as exc:
        raise click.ClickException(renderizar_error_yaml(exc)) from None
    except OSError as exc:
        raise click.ClickException(renderizar_error_archivo(exc)) from None
    except UnicodeDecodeError as exc:
        raise click.ClickException(renderizar_error_codificacion(exc)) from None

    click.echo(renderizar_plan(experimento))


__all__ = ["cli"]
