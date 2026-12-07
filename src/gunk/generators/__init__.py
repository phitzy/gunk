"""The output styles. REGISTRY maps each --style name to its generator class."""

from __future__ import annotations

from gunk.generators.base import Generator
from gunk.generators.code import CodeGenerator
from gunk.generators.hexdump import HexdumpGenerator
from gunk.generators.logs import LogGenerator
from gunk.generators.progress import ProgressGenerator

REGISTRY: dict[str, type[Generator]] = {
    g.name: g for g in (CodeGenerator, LogGenerator, HexdumpGenerator, ProgressGenerator)
}

__all__ = ["Generator", "REGISTRY"]
