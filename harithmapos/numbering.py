"""Bill numbers: INV-00001 for service invoices, SALE-00001 for item sales.

A bill gets its number when it is completed, not when it is started, so an
abandoned draft never leaves a gap. The last number used is kept in one
locked row per series: two counters completing at once take turns, and if
the save fails the number is given back with everything else. A voided bill
keeps its number, so the series has no holes to explain.

Until then a draft goes by its record id (#123).
"""
import re

from sqlalchemy import and_, or_

from harithmapos import db
from harithmapos.models import DocumentCounter, InvoiceHead, ItemInvoiceHead

SERIES = {InvoiceHead: 'service', ItemInvoiceHead: 'item_sale'}


def assign(document):
    """Give a bill the next number in its series, once. Does not commit."""
    series = SERIES.get(type(document))
    if series is None or document.invoice_no is not None:
        return
    counter = db.session.get(DocumentCounter, series, with_for_update=True, populate_existing=True)
    if counter is None:
        counter = DocumentCounter(series=series, last_number=0)
        db.session.add(counter)
    counter.last_number += 1
    document.invoice_no = counter.last_number
    db.session.flush()


def matches(model, text):
    """A filter for a number typed in a search box ('12', '#12', 'INV-00012'), or None if it isn't one.

    Finds the bill with that number, and the draft with that id.
    """
    found = re.fullmatch(rf'(?:#|{model.NUMBER_PREFIX}[\s-]*)?0*(\d{{1,9}})', (text or '').strip(), re.IGNORECASE)
    if not found:
        return None
    number = int(found.group(1))
    return or_(model.invoice_no == number, and_(model.invoice_no.is_(None), model.id == number))
