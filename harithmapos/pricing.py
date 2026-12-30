"""Prices by vehicle type.

An item has a normal price, and may have its own price for some vehicle
types (a body wash: 1,000 for a car, 1,500 for a van). A service invoice
uses the price for the vehicle's type, or the normal price if there is none
or the vehicle has no type. Item sales have no vehicle: always normal price.

Nothing here commits: the caller does.
"""
from harithmapos import db
from harithmapos.billing import money, to_decimal
from harithmapos.models import InvoiceHead, ItemPrice, VehicleType


def vehicle_types():
    return VehicleType.query.order_by(VehicleType.position, VehicleType.name).all()


def valid_type_id(value):
    """The id if it is a vehicle type that exists, else None."""
    try:
        return value and db.session.get(VehicleType, int(value)) and int(value) or None
    except (TypeError, ValueError):
        return None


def price_for(item, vehicle_type_id=None):
    """What one of `item` costs for a vehicle of this type."""
    if vehicle_type_id:
        for special in item.prices:
            if special.vehicle_type_id == vehicle_type_id:
                return money(special.unit_price)
    return money(to_decimal(item.unit_price))


def document_type_id(document):
    """The vehicle type that decides a document's prices (None for item sales)."""
    return document.vehicle.vehicle_type_id if isinstance(document, InvoiceHead) and document.vehicle else None


def set_prices(item, prices):
    """Set an item's prices by type: {vehicle_type_id: price, or None to use the normal price}."""
    current = {special.vehicle_type_id: special for special in item.prices}
    for type_id, price in prices.items():
        special = current.get(type_id)
        if price is None:
            if special is not None:
                db.session.delete(special)       # explicitly, so the audit log sees it go
                item.prices.remove(special)
        elif special is None:
            item.prices.append(ItemPrice(vehicle_type_id=type_id, unit_price=money(price)))
        elif money(special.unit_price) != money(price):
            special.unit_price = money(price)


def set_vehicle_type(vehicle, vehicle_type_id):
    """Change a vehicle's type and reprice its open bills. Returns how many lines changed price."""
    from harithmapos import lines
    if vehicle.vehicle_type_id == vehicle_type_id:
        return 0
    vehicle.vehicle_type_id = vehicle_type_id
    db.session.flush()
    drafts = [job for job in vehicle.invoices if job.is_draft]
    return sum(lines.reprice(job) for job in drafts)
