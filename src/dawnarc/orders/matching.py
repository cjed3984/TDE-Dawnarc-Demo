"""Reconocimiento de productos (docs/contrato_hermes.md §5). Función pura, solo stdlib."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from difflib import SequenceMatcher, get_close_matches

# Palabras de cantidad o envase que no distinguen un producto de otro.
STOPWORDS = frozenset(
    "de del la el los las un una unos unas caja cajas pack packs unidad unidades "
    "paquete paquetes bolsa bolsas".split()
)


def normalize(text: str) -> str:
    """Minúsculas, sin tildes ni signos y sin palabras de cantidad."""
    plain = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return " ".join(w for w in re.findall(r"[a-z0-9]+", plain) if w not in STOPWORDS)


def match_product(text: str, catalog: Iterable[tuple[int, list[str]]]) -> tuple[int, float] | None:
    """`catalog` = [(product_id, [nombre, alias...])]. Devuelve (product_id, confidence) o None."""
    names: dict[str, int] = {}
    for product_id, labels in catalog:
        for label in labels:
            if key := normalize(label):
                names.setdefault(key, product_id)
    wanted = normalize(text)
    if not wanted:
        return None
    if wanted in names:
        return names[wanted], 1.0
    close = get_close_matches(wanted, names, n=1, cutoff=0.75)
    if not close:
        return None
    return names[close[0]], round(SequenceMatcher(None, close[0], wanted).ratio(), 3)
