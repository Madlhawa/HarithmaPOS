"""Rules the database keeps itself, and what only PostgreSQL can show: migrations, locks, the payment trigger."""
import threading

import pytest
from sqlalchemy.exc import DBAPIError, IntegrityError

from conftest import POSTGRES_URI
from harithmapos import db, documents, ledger, lines, stock
from harithmapos.models import Customer, Item, ItemInvoiceDetail, ItemInvoiceHead, PurchaseOrderHead, StockMovement

postgres_only = pytest.mark.skipif(not POSTGRES_URI, reason="needs PostgreSQL (HARITHMA_TEST_DATABASE_URI)")


def _sale(quantity=None):
    sale = ItemInvoiceHead(customer_id=Customer.query.first().id)
    db.session.add(sale)
    db.session.commit()
    if quantity:
        lines.add_sale_line(sale, Item.query.first(), quantity)
        db.session.commit()
    return sale


def test_the_database_refuses_stock_below_zero(app):
    with app.app_context():
        Item.query.first().quantity = -1
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_the_database_refuses_an_empty_line_or_too_big_a_discount(app):
    with app.app_context():
        line = _sale(2).invoice_details[0]
        line.quantity = 0
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()
        line.discount_amount = line.total_price + 1
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_a_delivery_already_sold_cannot_be_taken_back(app):
    with app.app_context():
        item = Item.query.first()
        order = PurchaseOrderHead(supplier_id=1)
        db.session.add(order)
        db.session.commit()
        line = lines.add_purchase_line(order, item, 5)      # 10 + 5
        documents.complete(order)
        db.session.commit()
        _sale(12)                                             # 3 left
        with pytest.raises(documents.DocumentError, match="Only 3 of Engine oil left"):
            documents.void(order, 'wrong delivery')
        db.session.rollback()
        assert not order.is_void and item.quantity == 3 and line.id
        assert sum(m.change for m in StockMovement.query.filter_by(item_id=item.id)) == 3 - 10


@postgres_only
def test_migrations_build_exactly_what_the_models_say(app):
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext
    with app.app_context(), db.engine.connect() as connection:
        found = compare_metadata(MigrationContext.configure(connection), db.metadata)
    assert found == []


@postgres_only
def test_the_database_refuses_changing_a_payment(app):
    with app.app_context():
        ledger.post('expense', 100, 'cash', remarks='test')
        db.session.commit()
        for statement in ("UPDATE payment SET payment_amount = 1", "DELETE FROM payment"):
            with pytest.raises(DBAPIError, match="ledger"):
                db.session.execute(db.text(statement))
            db.session.rollback()


def _together(app, jobs):
    """Run each job in its own thread and app context, starting at the same moment. Returns their results."""
    start, results = threading.Barrier(len(jobs)), [None] * len(jobs)

    def run(index, job):
        with app.app_context():
            start.wait()
            try:
                results[index] = job() or 'ok'
                db.session.commit()
            except (stock.StockError, documents.DocumentError) as exc:
                results[index] = str(exc)
                db.session.rollback()
            finally:
                db.session.remove()
    threads = [threading.Thread(target=run, args=pair) for pair in enumerate(jobs)]
    [t.start() for t in threads]
    [t.join(20) for t in threads]
    return results


@postgres_only
def test_two_counters_cannot_both_sell_the_last_one(app):
    with app.app_context():
        stock.set_count(Item.query.first(), 1)
        db.session.commit()
        sale_ids = [_sale().id, _sale().id]

    def sell(sale_id):
        def job():
            sale, item = db.session.get(ItemInvoiceHead, sale_id), Item.query.first()   # both see 1 in stock
            lines.add_sale_line(sale, item, 1)
        return job
    results = _together(app, [sell(i) for i in sale_ids])
    assert sorted(r == 'ok' for r in results) == [False, True], results
    with app.app_context():
        assert Item.query.first().quantity == 0 and ItemInvoiceDetail.query.count() == 1


@postgres_only
def test_plus_pressed_on_two_screens_counts_twice(app):
    with app.app_context():
        line_id = _sale(1).invoice_details[0].id

    def plus():
        line = db.session.get(ItemInvoiceDetail, line_id)
        lines.change_quantity(lines.head_of(line), line, 1)
    assert _together(app, [plus, plus]) == ['ok', 'ok']
    with app.app_context():
        assert db.session.get(ItemInvoiceDetail, line_id).quantity == 3
        assert Item.query.first().quantity == 7
