"""CLI `dueldb` — CU-01; RF01; RNF04; RNF05; Feature A."""

from __future__ import annotations

import json
import math
import os
import sqlite3
from pathlib import Path

import click
import yaml

from dueldb.almacen.repositorio import ExperimentoRepo, PruebaRepo, crear_esquema
from dueldb.configuracion import (
    CAMPO_ARCHIVO,
    CAMPO_ID,
    ValidacionCreacionExperimento,
    cargar_experimento_desde_yaml,
    renderizar_error_archivo,
    renderizar_error_codificacion,
    renderizar_error_yaml,
    renderizar_plan,
)
from dueldb.modelo_generado.entidades import Experimento
from dueldb.motores import MotorSimulado
from dueldb.orquestador import DescartesAgotados, Orquestador

DUELDB_DB = "DUELDB_DB"
DUELDB_DB_DEFAULT = "dueldb.sqlite3"
CAMPO_DB = DUELDB_DB
CAMPO_TASAS_ERROR = "tasas-error"

MOTIVO_ID_INEXISTENTE = "no existe un Experimento con id={id_experimento}"
MOTIVO_RN09_UPDATE = "RN09: experimento con pruebas no se puede modificar"
MOTIVO_RN09_DELETE = "RN09: experimento con pruebas no se puede eliminar"


def _renderizar_experimento_json(experimento: Experimento) -> str:
    """Renderiza `Experimento`; campos + `Escenario`; `id`,`nombre`,`descripcion`,`motores`,`escenarios`,`limites`,`mínimos`,`umbrales`."""
    return json.dumps(experimento.model_dump(mode="json"), ensure_ascii=False, sort_keys=True)


def _renderizar_lista_json(experimentos: list[Experimento]) -> str:
    """Renderiza lista estable por `id`; no mutaciones; `motores`; `repeticiones`; `umbralError`; `maxDescartes`; duraciones."""
    return json.dumps(
        [experimento.model_dump(mode="json") for experimento in experimentos],
        ensure_ascii=False,
        sort_keys=True,
    )


def _conectar_solo_lectura() -> sqlite3.Connection | None:
    """Conecta `DUELDB_DB` `mode=ro`; no crea la base; no `crear_esquema`; no mutaciones. `DUELDB_DB_DEFAULT`."""
    db_path = Path(os.environ.get(DUELDB_DB, DUELDB_DB_DEFAULT)).expanduser()
    if not db_path.exists():
        return None
    uri = f"{db_path.resolve().as_uri()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _tabla_experimentos_existe(conn: sqlite3.Connection) -> bool:
    """Base vacía sin esquema; no crea tablas; `ExperimentoRepo` sobre `experimentos` si existe."""
    fila = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ? LIMIT 1",
        ("experimentos",),
    ).fetchone()
    return fila is not None


def _error_db(exc: sqlite3.Error | OSError) -> click.ClickException:
    motivo = str(exc) or exc.__class__.__name__
    return click.ClickException(f"{CAMPO_DB}: {motivo}")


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


@experiment.command(name="list")
def experiment_list() -> None:
    """Lista `Experimento` estable por `id`; no registra; no mutaciones; base vacía. CU-01; RF01; RNF04; RNF08."""
    conn: sqlite3.Connection | None = None
    experimentos: list[Experimento] = []
    try:
        conn = _conectar_solo_lectura()
        if conn is not None and _tabla_experimentos_existe(conn):
            experimentos = ExperimentoRepo(conn).list()
    except (sqlite3.Error, OSError) as exc:
        raise _error_db(exc) from None
    finally:
        if conn is not None:
            conn.close()

    click.echo(_renderizar_lista_json(experimentos))


@experiment.command(name="show")
@click.argument("id_experimento", metavar="<id>", type=int)
def experiment_show(id_experimento: int) -> None:
    """Muestra `Experimento` por `id`; `id` inexistente rechaza `id` + motivo; no altera. CU-01; RF01; RNF04; RNF08."""
    conn: sqlite3.Connection | None = None
    experimento: Experimento | None = None
    try:
        conn = _conectar_solo_lectura()
        if conn is not None and _tabla_experimentos_existe(conn):
            experimento = ExperimentoRepo(conn).get(id_experimento)
    except (sqlite3.Error, OSError) as exc:
        raise _error_db(exc) from None
    finally:
        if conn is not None:
            conn.close()

    if experimento is None:
        raise click.ClickException(
            f"{CAMPO_ID}: no existe un Experimento con id={id_experimento}"
        ) from None

    click.echo(_renderizar_experimento_json(experimento))


def _motivo_id_inexistente(id_experimento: int) -> str:
    return MOTIVO_ID_INEXISTENTE.format(id_experimento=id_experimento)


def _mensaje_rn09_update() -> str:
    return f"{CAMPO_ID}: {MOTIVO_RN09_UPDATE}"


def _mensaje_rn09_delete() -> str:
    return f"{CAMPO_ID}: {MOTIVO_RN09_DELETE}"


def _rollback_seguro(conn: sqlite3.Connection) -> None:
    try:
        conn.rollback()
    except sqlite3.Error:
        pass


@experiment.command(name="update")
@click.argument("id_experimento", metavar="<id>", type=int)
@click.argument("experimento_yaml", required=False, metavar="experimento.yaml")
def experiment_update(id_experimento: int, experimento_yaml: str | None) -> None:
    """Reemplaza `Experimento` por `<experimento.yaml>`; `id` inmutable; revalida; RN09. CU-01; RF01; RNF04; RN09."""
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
        conn.execute("BEGIN IMMEDIATE")

        repo_experimento = ExperimentoRepo(conn)
        if repo_experimento.get(id_experimento) is None:
            raise click.ClickException(
                f"{CAMPO_ID}: {_motivo_id_inexistente(id_experimento)}"
            ) from None

        if PruebaRepo(conn).exists_by_experimento(id_experimento):
            raise click.ClickException(_mensaje_rn09_update()) from None

        experimento_actualizado = experimento.model_copy(update={CAMPO_ID: id_experimento})
        if repo_experimento.update(experimento_actualizado) is None:
            raise click.ClickException(
                f"{CAMPO_ID}: {_motivo_id_inexistente(id_experimento)}"
            ) from None

        conn.commit()
    except click.ClickException:
        if conn is not None:
            _rollback_seguro(conn)
        raise
    except sqlite3.IntegrityError as exc:
        if conn is not None:
            _rollback_seguro(conn)
        if "RN09" in str(exc):
            raise click.ClickException(_mensaje_rn09_update()) from None
        raise _error_db(exc) from None
    except (sqlite3.Error, OSError) as exc:
        if conn is not None:
            _rollback_seguro(conn)
        raise _error_db(exc) from None
    finally:
        if conn is not None:
            conn.close()

    click.echo(f"{CAMPO_ID}: {id_experimento}")


@experiment.command(name="delete")
@click.argument("id_experimento", metavar="<id>", type=int)
def experiment_delete(id_experimento: int) -> None:
    """Elimina `Experimento` por `id`; RN09 si existe `Prueba` vinculada. CU-01; RF01; RNF04; RNF08; RN09."""
    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(os.environ.get(DUELDB_DB, DUELDB_DB_DEFAULT))
        conn.execute("PRAGMA foreign_keys = ON")
        crear_esquema(conn)
        conn.execute("BEGIN IMMEDIATE")

        repo_experimento = ExperimentoRepo(conn)
        if repo_experimento.get(id_experimento) is None:
            raise click.ClickException(
                f"{CAMPO_ID}: {_motivo_id_inexistente(id_experimento)}"
            ) from None

        if PruebaRepo(conn).exists_by_experimento(id_experimento):
            raise click.ClickException(_mensaje_rn09_delete()) from None

        if not repo_experimento.delete(id_experimento):
            raise click.ClickException(
                f"{CAMPO_ID}: {_motivo_id_inexistente(id_experimento)}"
            ) from None

        conn.commit()
    except click.ClickException:
        if conn is not None:
            _rollback_seguro(conn)
        raise
    except sqlite3.IntegrityError as exc:
        if conn is not None:
            _rollback_seguro(conn)
        if "RN09" in str(exc):
            raise click.ClickException(_mensaje_rn09_delete()) from None
        if conn is not None and PruebaRepo(conn).exists_by_experimento(id_experimento):
            raise click.ClickException(_mensaje_rn09_delete()) from None
        raise _error_db(exc) from None
    except (sqlite3.Error, OSError) as exc:
        if conn is not None:
            _rollback_seguro(conn)
        raise _error_db(exc) from None
    finally:
        if conn is not None:
            conn.close()

    click.echo(f"{CAMPO_ID}: {id_experimento}")


def _parsear_tasas_error(tasas_error: str | None) -> list[float]:
    """Valida `--tasas-error` antes de abrir la base; primer token inválido rechaza. RF09; RNF04."""
    if tasas_error is None:
        raise click.ClickException(f"{CAMPO_TASAS_ERROR}: campo obligatorio ausente") from None
    if not tasas_error.strip():
        raise click.ClickException(f"{CAMPO_TASAS_ERROR}: lista vacía") from None

    tasas: list[float] = []
    for token in (trozo.strip() for trozo in tasas_error.split(",")):
        if token == "":
            raise click.ClickException(f"{CAMPO_TASAS_ERROR}: token vacío") from None
        try:
            valor = float(token)
        except ValueError:
            raise click.ClickException(
                f"{CAMPO_TASAS_ERROR}: no es numérica: {token}"
            ) from None
        if not math.isfinite(valor):
            raise click.ClickException(f"{CAMPO_TASAS_ERROR}: no es finita: {token}") from None
        if not 0 <= valor <= 1:
            raise click.ClickException(
                f"{CAMPO_TASAS_ERROR}: fuera de [0, 1]: {token}"
            ) from None
        tasas.append(valor)
    return tasas


@experiment.command(name="run")
@click.argument("id_experimento", metavar="<id>", type=int)
@click.option("--tasas-error", required=False, default=None, metavar="<t1,t2,...>")
def experiment_run(id_experimento: int, tasas_error: str | None) -> None:
    """Ejecuta el `Experimento` con motor simulado y compuerta RN06. RF09; RN06; CU-02; RNF04."""
    tasas = _parsear_tasas_error(tasas_error)

    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(os.environ.get(DUELDB_DB, DUELDB_DB_DEFAULT))
        conn.execute("PRAGMA foreign_keys = ON")
        crear_esquema(conn)

        experimento = ExperimentoRepo(conn).get(id_experimento)
        if experimento is None:
            raise click.ClickException(
                f"{CAMPO_ID}: {_motivo_id_inexistente(id_experimento)}"
            ) from None

        try:
            resumen = Orquestador(conn, MotorSimulado(tasas)).ejecutar(experimento)
        except DescartesAgotados as exc:
            raise click.ClickException(
                f"maxDescartes: motor={exc.motor} escenario={exc.escenario} "
                f"repeticion={exc.repeticion} descartes={exc.descartes}"
            ) from None
    except click.ClickException:
        if conn is not None:
            _rollback_seguro(conn)
        raise
    except (sqlite3.Error, OSError) as exc:
        if conn is not None:
            _rollback_seguro(conn)
        raise _error_db(exc) from None
    finally:
        if conn is not None:
            conn.close()

    click.echo(f"{CAMPO_ID}: {id_experimento}")
    click.echo(f"validas: {resumen.validas}")
    click.echo(f"descartadas: {resumen.descartadas}")


__all__ = ["cli"]
