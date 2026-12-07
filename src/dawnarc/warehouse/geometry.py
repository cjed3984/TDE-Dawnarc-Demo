"""Plano de pasillos paralelos y distancias (solo biblioteca estándar)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WarehouseLayout:
    """Pasillos en x = i * aisle_spacing, transversales en y = 0 y y = L (metros)."""

    n_aisles: int
    positions_per_aisle: int
    location_length: float = 1.2
    aisle_spacing: float = 5.0
    depot_x: float = 0.0

    @property
    def aisle_length(self) -> float:
        return self.positions_per_aisle * self.location_length

    def aisle_x(self, aisle: int) -> float:
        return aisle * self.aisle_spacing

    def position_y(self, position: int) -> float:
        """Centro de la posición (numerada desde 1)."""
        return (position - 0.5) * self.location_length

    def validate(self) -> None:
        if self.n_aisles < 1 or self.positions_per_aisle < 1:
            raise ValueError("El plano necesita al menos un pasillo y una posición.")
        if self.location_length <= 0 or self.aisle_spacing <= 0:
            raise ValueError("Las longitudes del plano deben ser positivas.")
        if not 0 <= self.depot_x <= self.aisle_x(self.n_aisles - 1):
            raise ValueError("El depósito está fuera del plano.")


def shortest_distance(
    layout: WarehouseLayout, p: tuple[float, float], q: tuple[float, float]
) -> float:
    """Distancia caminando entre dos puntos (x, y) de la red.

    El depósito es un punto con y = 0, así que la misma fórmula le sirve.
    """
    (xa, ya), (xb, yb) = p, q
    if xa == xb:
        return abs(ya - yb)
    return abs(xa - xb) + min(ya + yb, 2 * layout.aisle_length - ya - yb)
