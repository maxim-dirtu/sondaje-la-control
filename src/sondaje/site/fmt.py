"""Locale strings and number formatting for the Romanian UI (visual-language.md §4).

Every user-facing string lives in ``locale/<lang>.toml``; code refers to it by key. The copy
follows docs/ux/copy-guidelines.md (T-051).
"""

import math
import numbers
import tomllib
from importlib import resources
from typing import Any

MINUS = "\u2212"


def needs_de(n: int) -> bool:
    """Romanian puts ``de`` between a number and its noun from 20 up: ``26 de zile``."""
    return n % 100 >= 20 or (n != 0 and n % 100 == 0)


def _is_int(value: Any) -> bool:
    return isinstance(value, numbers.Integral) and not isinstance(value, bool)


class _Count(int):
    """An integer placeholder value; ``{n:de}`` in a locale string adds ``de`` when needed."""

    def __format__(self, spec: str) -> str:
        if spec == "de":
            return f"{int(self)} de" if needs_de(int(self)) else str(int(self))
        return format(int(self), spec)


class Locale:
    def __init__(self, strings: dict[str, Any]) -> None:
        self._strings = strings

    @classmethod
    def load(cls, lang: str = "ro") -> "Locale":
        text = resources.files("sondaje.site").joinpath("locale", f"{lang}.toml").read_text("utf-8")
        return cls(tomllib.loads(text))

    def raw(self, key: str) -> Any:
        node: Any = self._strings
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                raise KeyError(f"missing locale key {key!r}")
            node = node[part]
        return node

    def __call__(self, key: str, **values: Any) -> str:
        text = self.raw(key)
        if not isinstance(text, str):
            raise KeyError(f"locale key {key!r} is not a string")
        if not values:
            return text
        return text.format(**{k: _Count(v) if _is_int(v) else v for k, v in values.items()})

    def has(self, key: str) -> bool:
        try:
            self.raw(key)
        except KeyError:
            return False
        return True

    # --- numbers -----------------------------------------------------------------------------

    @staticmethod
    def is_missing(value: Any) -> bool:
        if value is None:
            return True
        try:
            return math.isnan(float(value))
        except (TypeError, ValueError):
            return value == ""

    def number(self, value: Any, digits: int = 1) -> str:
        """``3.14159`` -> ``3,1``; thousands with a dot; a real minus sign."""
        if self.is_missing(value):
            return self("common.na")
        text = f"{abs(float(value)):,.{digits}f}"
        text = text.replace(",", "\u0000").replace(".", ",").replace("\u0000", ".")
        sign = MINUS if float(value) < 0 and float(text.replace(".", "").replace(",", ".")) else ""
        return f"{sign}{text}"

    def signed(self, value: Any, digits: int = 1) -> str:
        """Explicit plus for positive values: ``+3,1``, a real minus sign for negative ones."""
        if self.is_missing(value):
            return self("common.na")
        text = self.number(value, digits)
        return f"+{text}" if float(value) > 0 and text.strip("0,.") else text

    def pct(self, fraction: Any, digits: int = 1) -> str:
        """A share given as a fraction (0.214) as a percentage (``21,4%``)."""
        if self.is_missing(fraction):
            return self("common.na")
        return f"{self.number(float(fraction) * 100, digits)}%"

    def pct_points(self, value: Any, digits: int = 1) -> str:
        """A share already in percent (21.4) as ``21,4%``."""
        if self.is_missing(value):
            return self("common.na")
        return f"{self.number(value, digits)}%"

    def interval(self, low: Any, high: Any, digits: int = 1) -> str:
        if self.is_missing(low) or self.is_missing(high):
            return self("common.na")
        return self("common.interval", low=self.signed(low, digits), high=self.signed(high, digits))

    def count(self, n: int, one_key: str, many_key: str) -> str:
        """Romanian counting: ``1 zi``, ``3 zile``, ``26 de zile`` (``de`` from 20 up)."""
        n = int(n)
        if n == 1:
            return f"{n} {self(one_key)}"
        linker = f" {self('common.count_linker')}" if needs_de(n) else ""
        return f"{n}{linker} {self(many_key)}"

    def date(self, iso: Any) -> str:
        """``2024-11-28`` -> ``28 nov. 2024``; a month alone, ``2025-03`` -> ``mar. 2025``."""
        if self.is_missing(iso):
            return self("common.na")
        text = str(iso)[:10]
        months = self.raw("common.months")
        parts = text.split("-")
        if len(parts) == 1:
            return parts[0]
        if len(parts) == 2:
            year, month = parts
            return f"{months[int(month) - 1]} {year}"
        year, month, day = parts
        return f"{int(day)} {months[int(month) - 1]} {year}"
