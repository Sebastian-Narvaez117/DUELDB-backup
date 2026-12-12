"""Pruebas de esqueleto CLI — CU-01; RF01; RNF04; RNF05; Feature A 1.1."""

from click.testing import CliRunner

from dueldb.cli import cli


def test_importacion_dueldb() -> None:
    """El paquete `dueldb` y la CLI `dueldb` se pueden importar. CU-01; RF01."""
    import dueldb

    assert dueldb.__name__ == "dueldb"
    assert cli.name == "dueldb"


def test_dueldb_help() -> None:
    """`dueldb --help` responde con ayuda sin traceback. CU-01; RNF04."""
    resultado = CliRunner().invoke(cli, ["--help"])

    assert resultado.exit_code == 0, resultado.output
    assert "DuelDB" in resultado.output
    assert resultado.exception is None
