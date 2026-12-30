"""Prices by vehicle type: set on items, used on service invoices, never on item sales."""
from decimal import Decimal

import pytest

from harithmapos import db, documents, lines, pricing
from harithmapos.models import AuditLog, Customer, InvoiceHead, Item, ItemInvoiceHead, ItemPrice, Vehicle, VehicleType


@pytest.fixture
def ids(app):
    """Car and van; a wash at 1,000 (van 1,500); a car, a van and a vehicle with no type, each with an open job."""
    with app.app_context():
        car, van = VehicleType(name='Car', position=1), VehicleType(name='Van', position=2)
        wash = Item(name='Body wash', unit_of_measure='Job', unit_cost=100, unit_price=1000)
        db.session.add_all([car, van, wash])
        db.session.flush()
        pricing.set_prices(wash, {van.id: Decimal('1500')})
        out = {'car': car.id, 'van': van.id, 'wash': wash.id}
        owner_id = Customer.query.first().id
        for name, type_id in (('car', car.id), ('van', van.id), ('non', None)):
            vehicle = Vehicle(number=f'{name.upper()}-1111', owner_id=owner_id, vehicle_type_id=type_id)
            db.session.add(vehicle)
            db.session.flush()
            job = InvoiceHead(customer_id=owner_id, vehicle_id=vehicle.id)
            db.session.add(job)
            db.session.flush()
            out[f'{name}_vehicle'], out[f'{name}_job'] = vehicle.id, job.id
        db.session.commit()
        return out


def _add(client, job_id, item_id, **extra):
    return client.post(f'/app/invoice/detail/add/{job_id}', data={'item_id': item_id, 'quantity': 1, **extra},
                       follow_redirects=True).get_data(as_text=True)


def _prices(app, job_id):
    with app.app_context():
        return [line.unit_price for line in documents.lines_of(db.session.get(InvoiceHead, job_id))]


def test_a_service_invoice_uses_the_price_for_the_vehicle(app, staff, ids):
    for job, price in (('car_job', 1000), ('van_job', 1500)):
        _add(staff, ids[job], ids['wash'])
        assert _prices(app, ids[job]) == [price]


def test_an_item_sale_uses_the_normal_price(app, ids):
    with app.app_context():
        sale = ItemInvoiceHead(customer_id=1)
        db.session.add(sale)
        db.session.flush()
        assert lines.add_sale_line(sale, db.session.get(Item, ids['wash']), 1).unit_price == 1000


def test_no_type_warns_and_choosing_it_corrects_the_open_bill(app, staff, ids):
    assert 'has prices by vehicle type' in _add(staff, ids['non_job'], ids['wash'], discount_amount='50')
    _add(staff, ids['non_job'], 1)                              # engine oil: one price for all
    assert _prices(app, ids['non_job']) == [1000, 2000]
    with app.app_context():
        db.session.get(Item, 1).unit_price = 2500               # a later price change must not touch the bill
        db.session.commit()
    page = staff.post(f"/app/vehicle/{ids['non_vehicle']}/type", follow_redirects=True, data={
        'vehicle_type_id': ids['van'], 'next': f"/app/invoice/head/{ids['non_job']}"}).get_data(as_text=True)
    assert 'NON-1111 is now: Van' in page and 'price for that type' in page
    assert _prices(app, ids['non_job']) == [1500, 2000]
    with app.app_context():
        assert db.session.get(InvoiceHead, ids['non_job']).gross_price == 3450


def test_a_completed_bill_is_never_repriced(app, ids):
    with app.app_context():
        job = db.session.get(InvoiceHead, ids['car_job'])
        lines.add_sale_line(job, db.session.get(Item, ids['wash']), 1)
        documents.complete(job)
        db.session.commit()
        assert pricing.set_vehicle_type(job.vehicle, ids['van']) == 0
        db.session.commit()
        assert job.gross_price == 1000


def test_search_shows_the_price_for_the_vehicle(app, staff, ids):
    assert staff.get(f"/app/search/items?vehicle_type={ids['van']}&q=wash").json[0]['meta'] == '1,500.00'
    assert staff.get("/app/search/items?q=wash").json[0]['meta'] == '1,000.00'
    assert f"/app/search/items?vehicle_type={ids['van']}" in staff.get(f"/app/invoice/head/{ids['van_job']}").get_data(as_text=True)


def test_owner_sets_changes_and_clears_prices_on_the_item(app, owner, ids):
    form = {'name': 'Body wash', 'unit_of_measure': 'Job', 'unit_cost': '100', 'unit_price': '1000'}
    url = f"/app/item/{ids['wash']}/update"

    def saved():
        with app.app_context():
            return {p.vehicle_type_id: p.unit_price for p in ItemPrice.query}
    owner.post(url, data={**form, f"price_type_{ids['car']}": '1,100', f"price_type_{ids['van']}": '1600'})
    assert saved() == {ids['car']: 1100, ids['van']: 1600}
    page = owner.post(url, data={**form, f"price_type_{ids['van']}": 'abc'}, follow_redirects=True).get_data(as_text=True)
    assert 'Price for Van' in page and saved()[ids['van']] == 1600
    owner.post(url, data=form)                                    # boxes not on the page: prices stay
    assert len(saved()) == 2
    owner.post(url, data={**form, f"price_type_{ids['car']}": '', f"price_type_{ids['van']}": '1600'})
    assert saved() == {ids['van']: 1600}
    assert 'Van 1,600.00' in owner.get('/app/item').get_data(as_text=True)
    with app.app_context():
        logged = [(a.label, a.action, a.old_value, a.new_value) for a in AuditLog.query.filter_by(entity='item_price')]
    assert ('Item: Body wash, Van', 'changed', '1,500.00', '1,600.00') in logged
    assert any(row[:2] == ('Item: Body wash, Car', 'deleted') for row in logged), logged


def test_a_new_item_can_have_prices_by_type(app, owner, ids):
    owner.post('/app/item/create', data={'name': 'Vacuum', 'unit_of_measure': 'Job', 'unit_cost': '0',
                                         'unit_price': '500', f"price_type_{ids['van']}": '800'})
    with app.app_context():
        assert pricing.price_for(Item.query.filter_by(name='Vacuum').one(), ids['van']) == 800


def test_the_type_is_saved_wherever_a_vehicle_is_registered(app, staff, ids):
    staff.post('/app/customer/quick', data={'name': 'Nimal', 'number': 'QQQ-1111', 'vehicle_type_id': ids['van']})
    staff.post('/app/floor/add', data={'name': 'Sunil', 'number': 'FFF-1111', 'vehicle_type_id': ids['car'], 'start': 'queue'})
    staff.post('/app/insert_vehicle/', data={'number': 'VVV-1111', 'owner_id': 1, 'vehicle_type_id': ids['van']})
    staff.post('/app/insert_vehicle/', data={'number': 'BAD-1111', 'owner_id': 1, 'vehicle_type_id': '999'})
    with app.app_context():
        kinds = {v.number: v.vehicle_type_id for v in Vehicle.query}
    assert (kinds['QQQ-1111'], kinds['FFF-1111'], kinds['VVV-1111'], kinds['BAD-1111']) == (ids['van'], ids['car'], ids['van'], None)


def test_owner_manages_the_list(app, owner, staff, ids):
    owner.post('/app/vehicle-types/create', data={'name': 'Double cab'})
    assert 'already on the list' in owner.post('/app/vehicle-types/create', data={'name': 'double CAB'}, follow_redirects=True).get_data(as_text=True)
    assert "be deleted because it still has vehicles, item prices" in owner.post(f"/app/vehicle-types/{ids['van']}/delete", follow_redirects=True).get_data(as_text=True)
    with app.app_context():
        assert [t.name for t in pricing.vehicle_types()] == ['Car', 'Van', 'Double cab']
        new = VehicleType.query.filter_by(name='Double cab').one().id
    owner.post(f'/app/vehicle-types/{new}/delete')
    with app.app_context():
        assert VehicleType.query.count() == 2
    staff.post('/app/vehicle-types/create', data={'name': 'Bus'})
    with app.app_context():
        assert VehicleType.query.filter_by(name='Bus').count() == 0


def test_without_any_types_nothing_about_them_is_shown(app, owner):
    for page in ('/app/item', '/app/customer/', '/app/dashboard', '/app/floor'):
        assert 'ehicle type<' not in owner.get(page).get_data(as_text=True).replace('Vehicle types<', '')
