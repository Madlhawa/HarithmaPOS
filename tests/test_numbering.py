"""Bill numbers: given at completion, in order, with no gaps."""
import pytest

from conftest import POSTGRES_URI
from harithmapos import db, documents, lines, numbering
from harithmapos.models import AuditLog, Customer, InvoiceHead, Item, ItemInvoiceHead, PurchaseOrderHead, Vehicle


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
        assert _complete(third) == 'SALE-00001'
        assert _complete(first) == 'SALE-00002'
        assert abandoned.number == f'#{abandoned.id}'
        assert _complete(_job()) == 'INV-00001'          # services have their own series


def test_a_failed_completion_gives_its_number_back(app):
    with app.app_context():
        sale = _sale()
        documents.complete(sale)
        assert sale.invoice_no == 1
        db.session.rollback()
        assert sale.invoice_no is None and _complete(_sale()) == 'SALE-00001'


def test_a_void_bill_keeps_its_number(app):
    with app.app_context():
        sale, draft = _sale(), _sale()
        _complete(sale)
        documents.void(sale, 'mistake')
        documents.void(draft, 'left')
        db.session.commit()
        assert sale.number == 'SALE-00001' and draft.invoice_no is None
        assert _complete(_sale()) == 'SALE-00002'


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
    assert 'Invoice INV-00001' in page and f'Invoice #{job_id}' not in page
    assert 'INV-00001' in owner.get(f'/app/invoice/head/{job_id}/print').get_data(as_text=True)
    assert 'Draft <b>#1</b>' in owner.get(f'/app/invoice/head/{draft_id}/print').get_data(as_text=True)
    for typed in ('INV-00001', 'inv 1', 'INV-1'):
        found = owner.get('/app/invoice/head', query_string={'query': typed}).get_data(as_text=True)
        assert 'INV-00001' in found, typed
    assert owner.get('/app/search/invoices?q=inv-00001').json[0]['label'] == 'INV-00001 CAB-1234'
    assert 'invoice INV-00001' in owner.get('/app/item/1/stock').get_data(as_text=True)
    owner.post(f'/app/invoice/head/{job_id}/pay', data={'payment_amount': '2000', 'payment_method': 'cash'})
    assert 'Service invoice INV-00001' in owner.get('/app/payment').get_data(as_text=True)
    with app.app_context():
        assert AuditLog.query.filter(AuditLog.label.contains('service invoice INV-00001')).count() == 1


def test_text_that_is_not_a_number_is_not_searched_as_one(app):
    with app.app_context():
        assert numbering.matches(InvoiceHead, 'CAB-1234') is None
        assert numbering.matches(InvoiceHead, 'Kamal') is None
        assert numbering.matches(ItemInvoiceHead, 'INV-3') is None


@pytest.mark.skipif(not POSTGRES_URI, reason="needs PostgreSQL (HARITHMA_TEST_DATABASE_URI)")
def test_two_counters_completing_at_once_get_different_numbers(app):
    from test_database_rules import _together
    with app.app_context():
        _complete(_sale())
        ids = [_sale().id, _sale().id, _sale().id]
    jobs = [lambda i=i: documents.complete(db.session.get(ItemInvoiceHead, i)) and None for i in ids]
    assert _together(app, jobs + [jobs[0]]).count('ok') == 3      # the same bill twice: the second is refused
    with app.app_context():
        assert sorted(s.invoice_no for s in ItemInvoiceHead.query) == [1, 2, 3, 4]
