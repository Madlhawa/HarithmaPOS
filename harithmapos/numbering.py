"""Bill numbers: INV-HW1-2701-00001.

INV (so credit notes can have their own prefix later), the branch code from
Settings, the year and month the bill was completed (Colombo time), and a
running number that starts at 1 each month. Service invoices and item sales
share it: every bill to a customer is in one sequence.

A bill gets its number when it is completed, not when it is started, so an
abandoned draft never leaves a gap. The last number used is kept in one row
per branch and month, raised and locked in the same transaction: two
counters completing at once take turns, and if the save fails the number is
given back with everything else. A voided bill keeps its number.

The whole number is stored on the bill, so changing the branch code later
never changes a bill already made. The count belongs to the branch, not to
its code, so a new code carries on counting where the old one was.

Until then a draft goes by its record id (#123).
"""
import re

from sqlalchemy import and_, or_, text

from harithmapos import config, db
from harithmapos import settings as app_settings
from harithmapos.models import InvoiceHead, ItemInvoiceHead
from harithmapos.timeutils import to_local

PREFIX = 'INV'
BRANCH = 1          # one branch today; the counter is ready for more


def assign(document):
    """Give a bill the next number of the month it was completed in, once. Does not commit."""
    if not isinstance(document, (InvoiceHead, ItemInvoiceHead)) or document.bill_number:
        return
    month = to_local(document.completed_dttm, config.APP_TIMEZONE).strftime('%y%m')
    db.session.flush()
    # One statement, so the first two bills of a month can't both create the row.
    number = db.session.execute(text(
        "INSERT INTO document_counter (series, last_number) VALUES (:series, 1) "
        "ON CONFLICT (series) DO UPDATE SET last_number = document_counter.last_number + 1 "
        "RETURNING last_number"), {'series': f'{BRANCH}:{month}'}).scalar_one()
    document.bill_number = f"{PREFIX}-{app_settings.get('branch_code')}-{month}-{number:05d}"
    db.session.flush()


def matches(model, typed):
    """A filter for a number typed in a search box, or None if it isn't one.

    'INV-HW1-2701-00012', 'HW1-2701-12' or '2701-12' find that bill; '12' or
    '#12' finds number 12 of every month, and the draft with that id.
    """
    found = re.fullmatch(r'#?(?:(?:(?:INV-)?([A-Z0-9]{2,4})-)?(\d{4})-)?0*(\d{1,9})',
                         re.sub(r'\s*[\s-]\s*', '-', (typed or '').strip().upper()))
    if not found:
        return None
    code, month, number = found.groups()
    ending = f"-{month}-{int(number):05d}" if month else f"-{int(number):05d}"
    if code and code != PREFIX:                    # 'INV-2701-12': no branch code typed
        return model.bill_number == f"{PREFIX}-{code}{ending}"
    numbered = model.bill_number.like(f"%{ending}")
    return numbered if month else or_(numbered, and_(model.bill_number.is_(None), model.id == int(number)))
