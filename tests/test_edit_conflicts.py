"""Two people with the same bill open (edits.py)."""
import html
import re

import pytest

from harithmapos import config, db, documents, lines
from harithmapos.models import (Customer, Employee, InvoiceHead, Item, ItemInvoiceHead, Payment, PurchaseOrderHead,
                                Supplier, Vehicle, WashBay)


@pytest.fixture
def job(app):
    with app.app_context():
        db.session.add_all([WashBay(name='Bay 1'), WashBay(name='Bay 2'), Employee(name='Ruwan'), Employee(name='Saman')])
        vehicle = Vehicle(number='CAB-1234', owner_id=Customer.query.first().id)
        db.session.add(vehicle)
        db.session.flush()
        head = InvoiceHead(customer_id=vehicle.owner_id, vehicle_id=vehicle.id, washbay_id=1, employee_id=1)
        db.session.add(head)
        db.session.flush()
        lines.add_sale_line(head, Item.query.first(), 1)
        db.session.commit()
        return f'/app/invoice/head/{head.id}'


def _open(client, url):
    """The page's form as a browser would send it back unchanged."""
    page = client.get(url).get_data(as_text=True)
    form = {name: html.unescape(value) for name, value in re.findall(r'name="(opened\w*)" value="([^"]*)"', page)}
    assert set(form) == {'opened', 'opened_bill'}
    for name in ('employee_id', 'washbay_id', 'customer_id', 'supplier_id', 'supplier_invoice_id', 'current_milage',
                 'discount_amount', 'discount_pct'):
        found = re.search(rf'name="{name}"\s+value="([^"]*)"', page)
        if found:
            form[name] = found.group(1).replace(',', '')
    status = re.search(r'name="service_status"[^>]*value="(\d)" checked', page)
    if status:
        form['service_status'] = status.group(1)
    return form


def _send(client, url, form, **changes):
    return client.post(url, data={**form, **changes}, follow_redirects=True).get_data(as_text=True)


def _job(app):
    return db.session.get(InvoiceHead, 1)


def test_different_boxes_are_both_kept(app, owner, staff, job):
    mine, theirs = _open(owner, job), _open(staff, job)
    _send(staff, job, theirs, employee_id='2', service_status='2')
    assert 'Invoice saved' in _send(owner, job, mine, discount_amount='100', current_milage='45000')
    with app.app_context():
        head = _job(app)
        assert (head.employee_id, head.service_status, head.discount_amount, head.current_milage) == (2, 2, 100, 45000)


def test_the_floor_moving_the_car_does_not_stop_billing(app, owner, staff, job):
    mine = _open(owner, job)
    staff.post('/app/floor/1/move', data={'status': '2', 'washbay_id': '2', 'employee_id': '2'})
    _send(owner, job, mine, complete_invoice='1', received_amount='2000', payment_method='cash')
    with app.app_context():
        head = _job(app)
        assert head.is_completed and head.washbay_id == 2 and head.balance == 0


def test_the_same_box_changed_by_both_is_refused(app, owner, staff, job):
    mine, theirs = _open(owner, job), _open(staff, job)
    _send(staff, job, theirs, discount_amount='300')
    page = _send(owner, job, mine, discount_amount='500', employee_id='2')
    assert 'Someone else changed the bill discount' in page and 'value="300.00"' in page
    with app.app_context():
        assert _job(app).discount_amount == 300 and _job(app).employee_id == 1       # nothing of mine was saved
    _send(owner, job, _open(owner, job), discount_amount='500')
    with app.app_context():
        assert _job(app).discount_amount == 500


def test_both_making_the_same_change_is_fine(app, owner, staff, job):
    mine, theirs = _open(owner, job), _open(staff, job)
    _send(staff, job, theirs, discount_amount='300')
    assert 'Invoice saved' in _send(owner, job, mine, discount_amount='300.00')


def test_completing_a_bill_whose_items_changed_is_refused(app, owner, staff, job):
    mine = _open(owner, job)
    staff.post('/app/invoice/detail/add/1', data={'item_id': 1, 'quantity': 2})
    page = _send(owner, job, mine, complete_invoice='1', received_amount='2000', payment_method='cash')
    assert 'Someone else changed the items' in page
    with app.app_context():
        assert _job(app).is_draft and Payment.query.count() == 0
    _send(owner, job, _open(owner, job), complete_invoice='1', received_amount='6000', payment_method='cash')
    with app.app_context():
        assert _job(app).is_completed and _job(app).balance == 0


def test_a_bill_completed_twice_takes_the_money_once(app, owner, staff, job):
    mine, theirs = _open(owner, job), _open(staff, job)
    pay = {'complete_invoice': '1', 'received_amount': '2000', 'payment_method': 'cash'}
    _send(staff, job, theirs, **pay)
    assert 'is completed, so its items' in _send(owner, job, mine, **pay)
    with app.app_context():
        assert Payment.query.count() == 1 and _job(app).number.endswith('-00001')


def test_item_sales_and_purchase_orders_too(app, owner):
    with app.app_context():
        db.session.add_all([Customer(name='Nimal'), Customer(name='Sunil'), Supplier(name='B'), Supplier(name='C')])
        sale, order = ItemInvoiceHead(customer_id=1), PurchaseOrderHead(supplier_id=1)
        db.session.add_all([sale, order])
        db.session.commit()
        lines.add_sale_line(sale, Item.query.first(), 1)
        lines.add_purchase_line(order, Item.query.first(), 1)
        db.session.commit()
    for url, box, words in (('/app/item_invoice/head/1', 'customer_id', 'the customer'),
                            ('/app/purchase_order/head/1', 'supplier_id', 'the supplier')):
        first, second = _open(owner, url), _open(owner, url)
        _send(owner, url, second, **{box: '2'})
        assert f'Someone else changed {words}' in _send(owner, url, first, **{box: '3'})
    with app.app_context():
        assert db.session.get(ItemInvoiceHead, 1).customer_id == 2
        assert db.session.get(PurchaseOrderHead, 1).supplier_id == 2


def test_a_form_without_the_hidden_fields_still_saves(app, owner, job):
    assert 'Invoice saved' in _send(owner, job, {'service_status': '0'}, discount_amount='50', opened='not json')
    with app.app_context():
        assert _job(app).discount_amount == 50
