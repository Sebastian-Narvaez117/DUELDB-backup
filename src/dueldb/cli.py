"""CLI `dueldb` — CU-01; RF01; RNF04; RNF05; Feature A."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import click
import yaml

from dueldb.almacen.repositorio import ExperimentoRepo, crear_esquema
from dueldb.configuracion import (
    CAMPO_ARCHIVO,
    ValidacionCreacionExperimento,
    cargar_experimento_desde_yaml,
    renderizar_error_archivo,
    renderizar_error_codificacion,
    renderizar_error_yaml,
    renderizar_plan,
)

DUELDB_DB = "DUELDB_DB"
DUELDB_DB_DEFAULT = "dueldb.sqlite3"
CAMPO_DB = DUELDB_DB


@click.group(name="dueldb")
def cli() -> None:
    """DuelDB — experimentos reproducibles; Feature A `esqueleto-cli-config`."""


@cli.command(name="validate")
@click.argument("experimento_yaml", required=False, metavar="experimento.yaml")
def validate(experimento_yaml: str | None) -> None:
    """Valida un `Experimento` YAML y muestra el plan, sin persistir. CU-01; RF01; RNF04."""
    if experimento_yaml is None:
        raise click.ClickException(f"{CAMPO_ARCHIVO}: campo obligatorio ausente") from None

    archivo = Path(experimento_yaml)

    try:
        experimento = cargar_experimento_desde_yaml(archivo)
    except ValidacionCreacionExperimento as exc:
        raise click.ClickException("\n".join(exc.errores)) from None
    except yaml.YAMLError as exc:
        raise click.ClickException(renderizar_error_yaml(exc)) from None
    except OSError as exc:
        raise click.ClickException(renderizar_error_archivo(exc)) from None
    except UnicodeDecodeError as exc:
        raise click.ClickException(renderizar_error_codificacion(exc)) from None

    click.echo(renderizar_plan(experimento))


@cli.group(name="experiment")
def experiment() -> None:
    """Administra `Experimento`. Feature A `esqueleto-cli-config`; CU-01."""


@experiment.command(name="create")
@click.argument("experimento_yaml", required=False, metavar="experimento.yaml")
def experiment_create(experimento_yaml: str | None) -> None:
    """Crea `Experimento` desde `experimento.yaml`; `id` lo asigna repo. CU-01; RF01; RNF04; RN09."""
    if experimento_yaml is None:
        raise click.ClickException(f"{CAMPO_ARCHIVO}: campo obligatorio ausente") from None

    archivo = Path(experimento_yaml)

    try:
        experimento = cargar_experimento_desde_yaml(archivo)
    except ValidacionCreacionExperimento as exc:
        raise click.ClickException("\n".join(exc.errores)) from None
    except yaml.YAMLError as exc:
        raise click.ClickException(renderizar_error_yaml(exc)) from None
    except OSError as exc:
        raise click.ClickException(renderizar_error_archivo(exc)) from None
    except UnicodeDecodeError as exc:
        raise click.ClickException(renderizar_error_codificacion(exc)) from None

    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(os.environ.get(DUELDB_DB, DUELDB_DB_DEFAULT))
        conn.execute("PRAGMA foreign_keys = ON")
        crear_esquema(conn)
        creado = ExperimentoRepo(conn).create(experimento)
        conn.commit()
    except (sqlite3.Error, OSError) as exc:
        motivo = str(exc) or exc.__class__.__name__
        raise click.ClickException(f"{CAMPO_DB}: {motivo}") from None
    finally:
        if conn is not None:
            conn.close()

    click.echo(f"id: {creado.id}")


__all__ = ["cli"]
