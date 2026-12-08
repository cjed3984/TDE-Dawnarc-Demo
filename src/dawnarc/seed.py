"""Datos de demostración ficticios y reproducibles: `python -m dawnarc.seed [--reset]`."""

from __future__ import annotations

import argparse
import random
import sys
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from dawnarc.config import settings
from dawnarc.db import Base, SessionLocal, engine, utcnow
from dawnarc.models import (
    Customer,
    Inventory,
    Location,
    Order,
    OrderEvent,
    OrderLine,
    OrderSource,
    OrderStatus,
    PickingRoute,
    Product,
    Registration,
    RegistrationStatus,
    Role,
    StockMovement,
    User,
    WarehouseLayoutRow,
)

USERS = [
    ("Antonio", Role.GERENTE),
    ("Marta", Role.GESTOR_ALMACEN),
    ("Rafa", Role.ENCARGADO),
    ("Luis", Role.MOZO),
    ("Ana", Role.MOZO),
    ("Javi", Role.MOZO),
    ("Visitante", Role.VISITANTE),
]

CUSTOMERS = [
    "Bar La Esquina",
    "Restaurante El Faro",
    "Cafetería Sol y Sombra",
    "Taberna El Puerto",
    "Chiringuito La Ola",
    "Bodega San Juan",
    "Hotel Mirador",
    "Kiosko Paseo",
]

# (nombre, unidad, alias en minúsculas, stock mínimo). El código es PRD-<posición>.
# Ningún alias puede ser «birra»: el paso 3 del guion depende de que no se reconozca.
PRODUCTS: list[tuple[str, str, list[str], int]] = [
    ("Agua mineral 1,5 L (pack de 6)", "pack", ["agua", "agua grande", "botellas de agua"], 20),
    ("Agua mineral 0,5 L (pack de 12)", "pack", ["agua pequeña", "botellines de agua"], 15),
    ("Agua con gas 1 L (pack de 6)", "pack", ["agua con gas"], 10),
    (
        "Refresco de cola 33 cl (caja de 24)",
        "caja",
        ["cola", "refresco de cola", "latas de cola"],
        10,
    ),
    ("Refresco de cola sin azúcar 33 cl (caja de 24)", "caja", ["cola sin azúcar", "cola zero"], 8),
    ("Refresco de naranja 33 cl (caja de 24)", "caja", ["naranja", "refresco de naranja"], 8),
    ("Refresco de limón 33 cl (caja de 24)", "caja", ["limón", "refresco de limón"], 8),
    ("Tónica 20 cl (caja de 24)", "caja", ["tónica"], 6),
    ("Gaseosa 1,5 L (pack de 6)", "pack", ["gaseosa"], 6),
    ("Zumo de naranja 1 L (caja de 12)", "caja", ["zumo de naranja", "zumo naranja"], 6),
    ("Zumo de piña 1 L (caja de 12)", "caja", ["zumo de piña"], 4),
    ("Zumo de melocotón 20 cl (caja de 24)", "caja", ["zumo de melocotón", "melocotón"], 4),
    ("Cerveza sin alcohol 33 cl (caja de 24)", "caja", ["cerveza sin alcohol", "sin alcohol"], 8),
    ("Cerveza rubia 33 cl (caja de 24)", "caja", ["cerveza", "cerveza rubia", "tercios"], 15),
    ("Cerveza especial 33 cl (caja de 24)", "caja", ["cerveza especial"], 6),
    ("Cerveza rubia de barril 30 L", "barril", ["barril", "barril de cerveza"], 3),
    ("Cerveza tostada 33 cl (caja de 24)", "caja", ["cerveza tostada", "tostada"], 4),
    ("Vino tinto joven 75 cl (caja de 6)", "caja", ["vino tinto", "tinto"], 6),
    ("Vino blanco 75 cl (caja de 6)", "caja", ["vino blanco", "blanco"], 6),
    ("Vino rosado 75 cl (caja de 6)", "caja", ["vino rosado", "rosado"], 4),
    ("Vino dulce 75 cl (caja de 6)", "caja", ["vino dulce", "moscatel"], 3),
    ("Tinto de verano 1,5 L (pack de 6)", "pack", ["tinto de verano"], 6),
    ("Sangría 1,5 L (pack de 6)", "pack", ["sangría"], 4),
    ("Café en grano 1 kg", "unidad", ["café", "café en grano"], 10),
    ("Leche entera 1 L (pack de 6)", "pack", ["leche", "leche entera"], 12),
    ("Leche semidesnatada 1 L (pack de 6)", "pack", ["leche semi", "leche semidesnatada"], 10),
    ("Azúcar en sobres (caja de 1000)", "caja", ["azúcar", "sobres de azúcar"], 4),
    ("Aceite de oliva virgen extra 5 L", "unidad", ["aceite", "aceite de oliva"], 6),
    ("Aceite de girasol 5 L", "unidad", ["aceite de girasol", "girasol"], 4),
    ("Harina de trigo 1 kg (pack de 10)", "pack", ["harina"], 4),
    ("Tomate triturado 1 kg (caja de 12)", "caja", ["tomate", "tomate triturado"], 4),
    ("Atún en aceite (pack de 6)", "pack", ["atún", "latas de atún"], 6),
    ("Aceitunas aliñadas 1 kg", "unidad", ["aceitunas", "olivas"], 6),
    ("Patatas fritas 150 g (caja de 20)", "caja", ["patatas", "patatas fritas"], 6),
    ("Frutos secos variados 1 kg", "unidad", ["frutos secos"], 3),
    ("Servilletas de papel (paquete de 1000)", "paquete", ["servilletas"], 8),
    ("Vasos de plástico (paquete de 100)", "paquete", ["vasos", "vasos de plástico"], 6),
    ("Pajitas de papel (caja de 500)", "caja", ["pajitas"], 3),
    ("Hielo en cubitos 2 kg (bolsa)", "bolsa", ["hielo", "cubitos", "bolsa de hielo"], 10),
    ("Lavavajillas industrial 5 L", "unidad", ["lavavajillas", "detergente"], 3),
]

STOCK_FIXED = {
    "PRD-0001": 80,  # agua (guion)
    "PRD-0014": 72,  # cerveza rubia (guion)
    "PRD-0015": 30,  # cerveza especial (guion, paso 3)
    "PRD-0008": 3,  # bajo mínimo
    "PRD-0011": 2,  # bajo mínimo
    "PRD-0038": 1,  # bajo mínimo
    "PRD-0040": 2,  # bajo mínimo
    "PRD-0023": 0,  # sin stock
}
LAYOUT = {
    "n_aisles": 6,
    "positions_per_aisle": 20,
    "location_length": 1.2,
    "aisle_spacing": 5.0,
    "depot_x": 0.0,
}

# Pedidos sembrados: (cliente, minutos antes de `now`, estado final, nº de líneas, origen).
ORDERS: list[tuple[str, int, OrderStatus, int, OrderSource]] = [
    ("Hotel Mirador", 1500, OrderStatus.ENTREGADO, 4, OrderSource.WHATSAPP),
    ("Taberna El Puerto", 1380, OrderStatus.ENTREGADO, 3, OrderSource.MANUAL),
    ("Chiringuito La Ola", 1200, OrderStatus.EN_REPARTO, 5, OrderSource.WHATSAPP),
    ("Cafetería Sol y Sombra", 190, OrderStatus.EN_REPARTO, 3, OrderSource.WHATSAPP),
    ("Bodega San Juan", 160, OrderStatus.PREPARADO, 4, OrderSource.MANUAL),
    ("Kiosko Paseo", 130, OrderStatus.PREPARADO, 3, OrderSource.WHATSAPP),
    ("Restaurante El Faro", 100, OrderStatus.CONFIRMADO, 12, OrderSource.MANUAL),  # paso 4
    ("Hotel Mirador", 70, OrderStatus.CONFIRMADO, 4, OrderSource.WHATSAPP),
]
FLOW = [
    OrderStatus.CONFIRMADO,
    OrderStatus.EN_PREPARACION,
    OrderStatus.PREPARADO,
    OrderStatus.EN_REPARTO,
    OrderStatus.ENTREGADO,
]
# Quién hace cada paso del flujo en los pedidos sembrados.
ACTOR = {
    OrderStatus.CONFIRMADO: "Rafa",
    OrderStatus.EN_PREPARACION: "Rafa",
    OrderStatus.PREPARADO: "Luis",
    OrderStatus.EN_REPARTO: "Antonio",
    OrderStatus.ENTREGADO: "Antonio",
}
# Estados a los que solo se llega con una ruta de picking completada.
AFTER_ROUTE = {OrderStatus.PREPARADO, OrderStatus.EN_REPARTO, OrderStatus.ENTREGADO}
# Fuera de los pedidos sembrados: los de stock bajo o nulo (seguirán así) y los del guion
# (agua, cerveza rubia y especial empiezan la demo con su stock exacto).
NOT_IN_SEEDED_ORDERS = set(STOCK_FIXED)


# Historial de Bar La Esquina por Telegram (sugerencias y cadencia semanal de la demo):
# (hace cuántos días, [(código, cantidad)]).
HISTORY = [
    (21, [("PRD-0001", 3), ("PRD-0014", 2)]),
    (14, [("PRD-0001", 3), ("PRD-0014", 2), ("PRD-0025", 1)]),
    (7, [("PRD-0001", 4), ("PRD-0014", 2)]),
]


def location_code(aisle: int, position: int, side: str) -> str:
    return f"P{aisle:02d}-{position:03d}-{side}"


def reset_db() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def seed(session: Session, seed_value: int | None = None, now: datetime | None = None) -> None:
    """Carga los datos en una BD con las tablas vacías. Misma semilla y `now` → mismos datos."""
    rng = random.Random(settings.seed if seed_value is None else seed_value)
    now = now or utcnow()

    users = {name: User(name=name, role=role) for name, role in USERS}
    session.add_all(users.values())

    customers = {
        name: Customer(name=name, phone=f"346000000{i:02d}", city="Málaga", created_at=now)
        for i, name in enumerate(CUSTOMERS, start=1)
    }
    session.add_all(customers.values())

    session.add(WarehouseLayoutRow(**LAYOUT, created_at=now))
    locations = [
        Location(code=location_code(a, p, s), aisle=a, position=p, side=s, capacity=200)
        for a in range(LAYOUT["n_aisles"])
        for p in range(1, LAYOUT["positions_per_aisle"] + 1)
        for s in ("L", "R")
    ]
    session.add_all(locations)

    products = [
        Product(code=f"PRD-{i:04d}", name=name, unit=unit, aliases=aliases, min_stock=min_stock)
        for i, (name, unit, aliases, min_stock) in enumerate(PRODUCTS, start=1)
    ]
    session.add_all(products)
    session.flush()

    # Cada producto en 1 ubicación (el 10 % en 2), repartidos por todo el almacén;
    # como máximo un producto por ubicación.
    free = rng.sample(locations, k=len(locations))
    for product in products:
        total = STOCK_FIXED.get(product.code, rng.randint(product.min_stock + 15, 120))
        if rng.random() < 0.10 and total >= 2:
            first = rng.randint(1, total - 1)
            parts = [first, total - first]
        else:
            parts = [total]
        for qty in parts:
            session.add(Inventory(product_id=product.id, location_id=free.pop().id, stock=qty))

    orderable = [p for p in products if p.code not in NOT_IN_SEEDED_ORDERS]
    to_prepare: list[tuple[Order, OrderStatus, list[datetime]]] = []
    for n, (customer_name, minutes_ago, final, n_lines, source) in enumerate(ORDERS, start=1):
        created = now - timedelta(minutes=minutes_ago)
        chosen = rng.sample(orderable, k=n_lines)
        lines = [
            OrderLine(
                product_id=p.id,
                product_text=p.aliases[0] if source is OrderSource.WHATSAPP else p.name,
                quantity=rng.randint(1, 6),
                confidence=1.0 if source is OrderSource.MANUAL else round(rng.uniform(0.9, 1.0), 2),
            )
            for p in chosen
        ]
        raw_text = None
        if source is OrderSource.WHATSAPP:
            items = ", ".join(f"{ln.quantity} de {ln.product_text}" for ln in lines)
            raw_text = f"Hola, soy de {customer_name}. Mándame {items}. Gracias."
        order = Order(
            reference=f"PED-{n:04d}",
            customer_id=customers[customer_name].id,
            source=source,
            external_id=f"seed-{n:04d}" if source is OrderSource.WHATSAPP else None,
            raw_text=raw_text,
            status=final if final not in AFTER_ROUTE else OrderStatus.CONFIRMADO,
            review_reasons=[],
            created_at=created,
            lines=lines,
        )
        first_actor = "hermes" if source is OrderSource.WHATSAPP else "Rafa"
        first_note = (
            "Recibido por Hermes" if source is OrderSource.WHATSAPP else "Creado en el panel"
        )
        events = [
            OrderEvent(
                from_status=None,
                to_status=OrderStatus.PENDIENTE_REVISION,
                actor=first_actor,
                note=first_note,
                created_at=created,
            )
        ]
        previous = OrderStatus.PENDIENTE_REVISION
        when = created
        stamps = [created]
        for step in FLOW[: FLOW.index(final) + 1]:
            when = min(when + timedelta(minutes=rng.randint(8, 25)), now - timedelta(minutes=1))
            stamps.append(when)
            if step in AFTER_ROUTE or step is OrderStatus.EN_PREPARACION and final in AFTER_ROUTE:
                continue  # estos pasos los dan los servicios de verdad, más abajo
            auto = step is OrderStatus.CONFIRMADO and source is OrderSource.WHATSAPP
            events.append(
                OrderEvent(
                    from_status=previous,
                    to_status=step,
                    actor="sistema" if auto else ACTOR[step],
                    note="Confirmado automáticamente" if auto else None,
                    created_at=when,
                )
            )
            previous = step
        order.events = events
        order.updated_at = when
        session.add(order)
        if final in AFTER_ROUTE:
            to_prepare.append((order, final, stamps))

    session.flush()
    for order, final, stamps in to_prepare:
        _prepare_with_services(session, order, final, stamps, users)
    _seed_telegram(session, customers["Bar La Esquina"], products, users, now)
    session.commit()


def _seed_telegram(
    session: Session,
    customer: Customer,
    products: list[Product],
    users: dict[str, User],
    now: datetime,
) -> None:
    """Va al final para no mover los ids PED-0001…0008."""
    by_code = {p.code: p for p in products}
    for n, (days_ago, items) in enumerate(HISTORY, start=len(ORDERS) + 1):
        created = now - timedelta(days=days_ago)
        stamps = [created + timedelta(minutes=20 * i) for i in range(len(FLOW) + 1)]
        lines = []
        for code, quantity in items:
            product = by_code[code]
            # Se repone lo que va a salir: el guion empieza con el stock exacto de STOCK_FIXED.
            row = session.scalars(
                select(Inventory).where(Inventory.product_id == product.id).limit(1)
            ).one()
            row.stock += quantity
            lines.append(
                OrderLine(
                    product_id=product.id,
                    product_text=product.aliases[0],
                    quantity=quantity,
                    confidence=1.0,
                )
            )
        items_text = ", ".join(f"{ln.quantity} de {ln.product_text}" for ln in lines)
        order = Order(
            reference=f"PED-{n:04d}",
            customer_id=customer.id,
            source=OrderSource.TELEGRAM,
            external_id=f"seed-{n:04d}",
            raw_text=f"Hola, mándame {items_text}. Gracias.",
            status=OrderStatus.CONFIRMADO,
            review_reasons=[],
            created_at=created,
            lines=lines,
            events=[
                OrderEvent(
                    to_status=OrderStatus.PENDIENTE_REVISION,
                    actor="hermes",
                    note="Recibido por Hermes",
                    created_at=stamps[0],
                ),
                OrderEvent(
                    from_status=OrderStatus.PENDIENTE_REVISION,
                    to_status=OrderStatus.CONFIRMADO,
                    actor="sistema",
                    note="Confirmado automáticamente",
                    created_at=stamps[1],
                ),
            ],
        )
        session.add(order)
        session.flush()
        _prepare_with_services(session, order, OrderStatus.ENTREGADO, stamps, users)
    # Alta de ejemplo para la cola de revisión. Todo inventado (el ID 999… no es de nadie).
    session.add(
        Registration(
            telegram_user_id="9990000001",
            telegram_name="Nerea (ficticia)",
            business_name="Cafetería La Brisa",
            tax_id="B00000099",
            address="Calle Inventada 12",
            city="Málaga",
            contact_name="Nerea Campos",
            phone="34600000099",
            status=RegistrationStatus.PENDIENTE,
            created_at=now - timedelta(minutes=45),
        )
    )


def _prepare_with_services(
    session: Session,
    order: Order,
    final: OrderStatus,
    stamps: list[datetime],
    users: dict[str, User],
) -> None:
    """Ruta generada, recorrida y completada con los servicios reales (stock descontado y
    metros ahorrados de verdad); después se fechan los pasos según `stamps` para que el
    seed sea reproducible."""
    from dawnarc.orders import service as orders_service
    from dawnarc.warehouse import service as warehouse_service

    rafa, luis, antonio = users["Rafa"], users["Luis"], users["Antonio"]
    route_id = warehouse_service.create_picking_route(
        session, order.id, rafa.id, assigned_user_id=luis.id
    )
    route = session.get_one(PickingRoute, route_id)
    for stop in list(route.stops):
        warehouse_service.confirm_stop(session, route_id, stop.seq, stop.location.code, luis)
    for step in (OrderStatus.EN_REPARTO, OrderStatus.ENTREGADO)[: FLOW.index(final) - 2]:
        orders_service.change_status(session, order.id, step, antonio)
    session.flush()

    session.expire_all()  # los servicios escriben con UPDATE: recargar antes de fechar
    events = session.scalars(
        select(OrderEvent).where(OrderEvent.order_id == order.id).order_by(OrderEvent.id)
    ).all()
    assert len(events) == len(stamps), (order.reference, len(events), len(stamps))
    for event, stamp in zip(events, stamps, strict=True):
        event.created_at = stamp
    started, finished = stamps[2], stamps[3]  # EN_PREPARACION y PREPARADO
    route = session.get_one(PickingRoute, route_id)
    route.created_at, route.updated_at = started, finished
    for i, stop in enumerate(route.stops, start=1):
        stop.confirmed_at = started + (finished - started) * i / len(route.stops)
    for movement in session.scalars(
        select(StockMovement).where(StockMovement.order_id == order.id)
    ):
        movement.created_at = finished
    session.get_one(Order, order.id).updated_at = stamps[-1]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Carga los datos de demostración de DawnArc.")
    parser.add_argument("--reset", action="store_true", help="borra la BD y la vuelve a crear")
    parser.add_argument("--seed", type=int, default=None, help="semilla (por defecto DAWNARC_SEED)")
    args = parser.parse_args(argv)
    if args.reset:
        reset_db()
    else:
        Base.metadata.create_all(engine)
    with SessionLocal() as session:
        if session.scalar(select(User.id).limit(1)) is not None:
            print("La base de datos ya tiene datos. Usa --reset para empezar de cero.")
            return 1
        seed(session, args.seed)
    print("Datos de demostración cargados.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
