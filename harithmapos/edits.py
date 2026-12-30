"""Two people with the same bill open: neither silently undoes the other's work.

Each bill page sends back, in hidden fields, what every box held when the
page was opened. On save, box by box:

  * you didn't change it: whatever is in the database now stays (so the floor
    moving a car on doesn't get undone by a counter page opened earlier);
  * you changed it and nobody else did: yours is saved;
  * you both changed it, to different things: nothing is saved and the page
    says which box, showing the other person's value.

Completing also checks that the lines are the ones you were looking at.
A form without the hidden fields is saved as it is.
"""
import json
from decimal import Decimal, InvalidOperation

from harithmapos.billing import to_decimal
from harithmapos.documents import DocumentError


def _plain(value):
    """One text form per value: None and '' are the same, and so are 5, 5.00 and '5'."""
    if value is None or value == '':
        return ''
    try:
        number = Decimal(str(value))
        return f"{number.normalize():f}" if number.is_finite() else str(value)
    except InvalidOperation:
        return str(value).strip()


def lines_seen(document):
    """A fingerprint of the bill's lines: how many, and what they come to before the bill discount."""
    from harithmapos.documents import lines_of
    lines = lines_of(document)
    total = sum((to_decimal(getattr(line, 'gross_price', None) or line.total_cost) for line in lines), Decimal(0))
    return f"{len(lines)}:{_plain(total)}"


def opened(document, *fields):
    """For the page's hidden field: what these boxes hold now, as JSON."""
    return json.dumps({name: _plain(getattr(document, name)) for name in fields})


def opened_bill(document, discount='discount_amount'):
    """Like opened(), for the part of the page that is refreshed whenever lines change."""
    return json.dumps({discount: _plain(getattr(document, discount)), 'lines': lines_seen(document)})


def _sent(form_data):
    values = {}
    for name in ('opened', 'opened_bill'):
        try:
            part = json.loads(form_data.get(name) or '{}')
        except ValueError:
            continue
        if isinstance(part, dict):
            values.update(part)
    return values


def merge(document, form_data, submitted):
    """Decide each box's value. `submitted` is {field: (label, value typed)}. Returns {field: value to save}.

    The document must be locked (documents.lock), so what is compared is what is overwritten.
    """
    before, result, clashes = _sent(form_data), {}, []
    for name, (label, typed) in submitted.items():
        now = getattr(document, name)
        if name not in before or _plain(typed) == _plain(now) or before[name] == _plain(now):
            result[name] = typed
        elif before[name] == _plain(typed):
            result[name] = now
        else:
            clashes.append(label)
    if clashes:
        raise DocumentError(f"Someone else changed the {' and the '.join(clashes)} while you had this page open. "
                            "Nothing was saved. Their change is shown below: check it, then make yours again if it is still needed.")
    return result


def require_same_lines(document, form_data):
    """Refuse to complete a bill whose lines are not the ones on the person's screen."""
    seen = _sent(form_data).get('lines')
    if seen is not None and seen != lines_seen(document):
        raise DocumentError("Someone else changed the items on this bill while you had it open, so it was not completed. "
                            "Check the items and the total, then press Complete again.")
