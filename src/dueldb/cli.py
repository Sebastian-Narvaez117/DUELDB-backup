"""CLI `dueldb` — CU-01; RF01; RNF04; RNF05; Feature A."""

from __future__ import annotations

import click


@click.group(name="dueldb")
def cli() -> None:
    """DuelDB — experimentos reproducibles; Feature A `esqueleto-cli-config`."""


__all__ = ["cli"]
