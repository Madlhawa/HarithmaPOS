"""Bill numbers (INV-HW1-2701-00001): given at completion, in order, with no gaps, starting again each month."""
from datetime import datetime, timezone

import pytest

from conftest import POSTGRES_URI
from harithmapos import config, db, documents, lines, numbering
from harithmapos import settings as app_settings
from harithmapos.models import AuditLog, Customer, InvoiceHead, Item, ItemInvoiceHead, PurchaseOrderHead, Vehicle

from harithmapos.timeutils import to_local, utcnow


def _no(number, code='HW1'):
    return f"INV-{code}-{to_local(utcnow(), config.APP_TIMEZONE):%y%m}-{number:05d}"


def _sale():
    sale = ItemInvoiceHead(customer_id=Customer.query.first().id)
    db.session.add(sale)
    db.session.commit()
    lines.add_sale_line(sale, Item.query.first(), 1)
    db.session.commit()
    return sale


def _job(plate='CAB-1234'):
    vehicle = Vehicle(number=plate, owner_id=Customer.query.first().id)
    db.session.add(vehicle)
    db.session.flush()
    job = InvoiceHead(customer_id=vehicle.owner_id, vehicle_id=vehicle.id)
    db.session.add(job)
    db.session.commit()
    lines.add_sale_line(job, Item.query.first(), 1)
    db.session.commit()
    return job


def _complete(document):
    documents.complete(document)
    db.session.commit()
    return document.number


def test_numbers_follow_completion_and_an_abandoned_draft_leaves_no_gap(app):
    with app.app_context():
        first, abandoned, third = _sale(), _sale(), _sale()
        assert first.number == f'#{first.id}'
        assert _complete(third) == _no(1)
        assert _complete(first) == _no(2)
        assert abandoned.number == f'#{abandoned.id}'
        assert _complete(_job()) == _no(3)          # one sequence for services and sales


def test_a_failed_completion_gives_its_number_back(app):
    with app.app_context():
        sale = _sale()
        documents.complete(sale)
        assert sale.bill_number == _no(1)
        db.session.rollback()
        assert sale.bill_number is None and _complete(_sale()) == _no(1)


def test_a_void_bill_keeps_its_number(app):
    with app.app_context():
        sale, draft = _sale(), _sale()
        _complete(sale)
        documents.void(sale, 'mistake')
        documents.void(draft, 'left')
        db.session.commit()
        assert sale.number == _no(1) and draft.bill_number is None
        assert _complete(_sale()) == _no(2)


def test_purchase_orders_are_not_numbered(app):
    with app.app_context():
        order = PurchaseOrderHead(supplier_id=1)
        db.session.add(order)
        db.session.commit()
        lines.add_purchase_line(order, Item.query.first(), 1)
        documents.complete(order)
        assert documents.label(order) == f'Purchase order #{order.id}'


def test_screens_prints_and_search_use_the_number(app, owner):
    with app.app_context():
        _job('CAA-1111')                                  # a draft, so ids and numbers differ
        job = _job()
        _complete(job)
        job_id, draft_id = job.id, 1
    page = owner.get(f'/app/invoice/head/{job_id}').get_data(as_text=True)
    assert f'Invoice {_no(1)}' in page and f'Invoice #{job_id}' not in page
    assert _no(1) in owner.get(f'/app/invoice/head/{job_id}/print').get_data(as_text=True)
    assert 'Draft <b>#1</b>' in owner.get(f'/app/invoice/head/{draft_id}/print').get_data(as_text=True)
    month = _no(1)[8:12]
    for typed in (_no(1), _no(1).lower(), f'hw1-{month}-1', f'{month}-1', f'inv {month} 1', '00001', '1'):
        found = owner.get('/app/invoice/head', query_string={'query': typed}).get_data(as_text=True)
        assert _no(1) in found, typed
    assert _no(1) not in owner.get('/app/invoice/head?query=2001-1').get_data(as_text=True)
    assert owner.get('/app/search/invoices?q=' + _no(1)).json[0]['label'] == _no(1) + ' CAB-1234'
    assert f'invoice {_no(1)}' in owner.get('/app/item/1/stock').get_data(as_text=True)
    owner.post(f'/app/invoice/head/{job_id}/pay', data={'payment_amount': '2000', 'payment_method': 'cash'})
    assert f'Service invoice {_no(1)}' in owner.get('/app/payment').get_data(as_text=True)
    with app.app_context():
        assert AuditLog.query.filter(AuditLog.label.contains(f'service invoice {_no(1)}')).count() == 1


def test_the_count_starts_again_each_month_by_colombo_time(app, monkeypatch):
    # 18:30 UTC on 31 January is midnight, 1 February, in Colombo.
    moments = [datetime(2027, 1, 31, 18, 29, tzinfo=timezone.utc), datetime(2027, 1, 31, 18, 31, tzinfo=timezone.utc),
               datetime(2027, 2, 1, 5, 0, tzinfo=timezone.utc)]
    with app.app_context():
        numbers = []
        for moment in moments:
            sale = _sale()
            monkeypatch.setattr(documents, 'utcnow', lambda moment=moment: moment)
            numbers.append(_complete(sale))
        assert numbers == ['INV-HW1-2701-00001', 'INV-HW1-2702-00001', 'INV-HW1-2702-00002']


def test_a_new_branch_code_is_for_new_bills_and_the_count_carries_on(app, owner):
    def save(code):
        return owner.post('/app/settings/business', follow_redirects=True, data={
            'business_name': 'Shop', 'business_address': 'x', 'business_phone': '', 'branch_code': code}).get_data(as_text=True)
    with app.app_context():
        first_id = _sale().id
        _complete(db.session.get(ItemInvoiceHead, first_id))
    for wrong in ('', 'A', 'TOOLONG', 'A B', 'A-1'):
        assert 'letters or digits, without spaces' in save(wrong), wrong
    save(' dun ')
    with app.app_context():
        assert app_settings.get('branch_code') == 'DUN'
        assert _complete(_sale()) == _no(2, 'DUN')
        assert db.session.get(ItemInvoiceHead, first_id).number == _no(1)


def test_text_that_is_not_a_number_is_not_searched_as_one(app):
    with app.app_context():
        assert numbering.matches(InvoiceHead, 'CAB-1234') is None
        assert numbering.matches(InvoiceHead, 'Kamal') is None
        assert numbering.matches(ItemInvoiceHead, 'SALE-3') is None


@pytest.mark.skipif(not POSTGRES_URI, reason="needs PostgreSQL (HARITHMA_TEST_DATABASE_URI)")
def test_two_counters_completing_at_once_get_different_numbers(app):
    from test_database_rules import _together
    with app.app_context():
        _complete(_sale())
        ids = [_sale().id, _sale().id, _sale().id]
    jobs = [lambda i=i: documents.complete(db.session.get(ItemInvoiceHead, i)) and None for i in ids]
    assert _together(app, jobs + [jobs[0]]).count('ok') == 3      # the same bill twice: the second is refused
    with app.app_context():
        assert sorted(s.bill_number for s in ItemInvoiceHead.query) == [_no(n) for n in (1, 2, 3, 4)]
