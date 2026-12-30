"""Bringing the shop's lists in from a spreadsheet: items and services, and customers with their vehicles.

All or nothing: if any row has a problem nothing is saved, and every problem
is listed with its row number, so the file can be fixed and sent again. Rows
already in the system (same item name, same plate) are skipped, never
changed, so sending a file twice does no harm.

read_table() turns an .xlsx or .csv file into rows of text; import_items()
and import_customers() check and add them. Nothing here commits: the caller
does, or rolls back after a trial run.
"""
import csv
import io
import re
import zipfile
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from email_validator import EmailNotValidError, validate_email

from harithmapos import config, db, pricing, stock
from harithmapos.formfields import MAX_AMOUNT, MAX_QUANTITY
from harithmapos.models import Customer, Item, Vehicle
from harithmapos.textutils import normalize_phone, normalize_plate, plate_key

MAX_ROWS = 2000
MAX_BYTES = 2 * 1024 * 1024
MAX_COLUMNS = 60
PRICE_FOR = 'Price for '

# (heading, needed)
ITEM_COLUMNS = [('Name', True), ('Description', False), ('Unit', False), ('Quantity in stock', False),
                ('Cost', False), ('Price', True), ('Discount %', False)]
CUSTOMER_COLUMNS = [('Customer name', True), ('Phone', False), ('Address', False), ('Email', False),
                    ('Vehicle number', False), ('Vehicle type', False), ('Make', False), ('Model', False), ('Year', False)]


class ImportProblem(Exception):
    """The file can't be used at all. The message is safe to show."""


@dataclass
class Result:
    added: dict = field(default_factory=dict)       # what -> how many
    skipped: list = field(default_factory=list)     # (row number, why)
    problems: list = field(default_factory=list)    # (row number, what is wrong)
    unused: list = field(default_factory=list)      # headings nobody reads

    def count(self, what):
        self.added[what] = self.added.get(what, 0) + 1

    @property
    def summary(self):
        """'1 service and 12 stock items', or '' if nothing is new."""
        return ' and '.join(f"{n:,} {what if n == 1 else what + 's'}" for what, n in self.added.items())


# ---------------------------------------------------------------------------
# Reading the file
# ---------------------------------------------------------------------------

def _text(value):
    """A cell as someone would read it. Excel gives a phone number typed as a number back as 771234567.0."""
    if value is None:
        return ''
    if isinstance(value, float):
        value = Decimal(repr(value))
        return f"{value.normalize():f}"
    if isinstance(value, (datetime, date)):
        return value.strftime('%Y-%m-%d')
    return str(value).strip()


def _heading(value):
    return re.sub(r'[^a-z0-9%]+', ' ', _text(value).lower()).strip()


def _rows_of_xlsx(data):
    from openpyxl import load_workbook
    try:
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        sheet = book.worksheets[0]
        for row in sheet.iter_rows(max_col=MAX_COLUMNS, values_only=True):
            yield [_text(cell) for cell in row]
    except (zipfile.BadZipFile, KeyError, ValueError, IndexError, OSError) as exc:
        raise ImportProblem("That Excel file could not be read. Open it in Excel, save it again as .xlsx and retry.") from exc


def _rows_of_csv(data):
    try:
        text = data.decode('utf-8-sig')
    except UnicodeDecodeError:
        text = data.decode('cp1252', errors='replace')
    first = text.split('\n', 1)[0]
    delimiter = max(',;\t', key=first.count)
    try:
        for row in csv.reader(io.StringIO(text, newline=''), delimiter=delimiter):
            yield [_text(cell) for cell in row[:MAX_COLUMNS]]
    except csv.Error as exc:
        raise ImportProblem("That CSV file could not be read. Save it again as .xlsx and retry.") from exc


def read_table(filename, data):
    """The first sheet as (headings, [(row number, {heading: text})]). Empty rows are left out."""
    name = (filename or '').lower()
    if len(data) > MAX_BYTES:
        raise ImportProblem("The file is larger than 2 MB. Split it into smaller files.")
    if name.endswith('.xlsx'):
        rows = _rows_of_xlsx(data)
    elif name.endswith('.csv'):
        rows = _rows_of_csv(data)
    elif name.endswith('.xls'):
        raise ImportProblem("That is an old Excel file (.xls). Save it as .xlsx and retry.")
    else:
        raise ImportProblem("Choose an Excel file (.xlsx) or a .csv file.")
    headings, table = None, []
    for number, cells in enumerate(rows, 1):
        if not any(cells):
            continue
        if headings is None:
            headings = cells
            continue
        if len(table) >= MAX_ROWS:
            raise ImportProblem(f"The file has more than {MAX_ROWS:,} rows. Split it into smaller files.")
        table.append((number, {_heading(h): cell for h, cell in zip(headings, cells) if h}))
    if headings is None:
        raise ImportProblem("The file is empty.")
    if not table:
        raise ImportProblem("There is nothing under the headings yet. Fill in the first sheet and retry.")
    return [h for h in headings if h], table


def _check_headings(headings, columns, result):
    known = {_heading(name) for name, _ in columns}
    given = [_heading(h) for h in headings]
    missing = [name for name, needed in columns if needed and _heading(name) not in given]
    if missing:
        raise ImportProblem(f"The first row must have the column {' and '.join(repr(m) for m in missing)}. "
                            "Start from the template to get the headings right.")
    twice = sorted({h for h in headings if given.count(_heading(h)) > 1})
    if twice:
        raise ImportProblem(f"The column {twice[0]!r} is there twice. Remove one.")
    result.unused = [h for h in headings if _heading(h) not in known]


# ---------------------------------------------------------------------------
# Checking cells
# ---------------------------------------------------------------------------

class _Row:
    """One row being checked: collects what is wrong instead of stopping at the first problem."""
    def __init__(self, number, cells, result):
        self.number, self.cells, self.result, self.ok = number, cells, result, True

    def problem(self, message):
        self.ok = False
        self.result.problems.append((self.number, message))

    def text(self, name, longest, needed=False, shortest=0):
        value = self.cells.get(_heading(name), '')
        if not value:
            if needed:
                self.problem(f"{name} is empty.")
            return None
        if len(value) > longest:
            self.problem(f"{name} is too long: {longest} characters at most.")
        elif len(value) < shortest:
            self.problem(f"{name} is too short.")
        return value

    def number_(self, name, largest, needed=False, places=2):
        value = self.cells.get(_heading(name), '')
        if not value:
            if needed:
                self.problem(f"{name} is empty.")
            return None
        cleaned = re.sub(r'^(rs\.?|lkr)', '', value.replace(',', '').replace(' ', ''), flags=re.IGNORECASE).rstrip('%')
        try:
            amount = Decimal(cleaned)
        except InvalidOperation:
            amount = None
        if amount is None or not amount.is_finite():
            self.problem(f"{name}: {value!r} is not a number.")
        elif not 0 <= amount <= largest:
            self.problem(f"{name} must be between 0 and {largest:,}.")
        else:
            return amount.quantize(Decimal(1).scaleb(-places), rounding='ROUND_HALF_UP')
        return None


# ---------------------------------------------------------------------------
# Items and services
# ---------------------------------------------------------------------------

def item_columns():
    """The item columns, with one price column per vehicle type."""
    return ITEM_COLUMNS + [(PRICE_FOR + kind.name, False) for kind in pricing.vehicle_types()]


def import_items(headings, table, user=None):
    result = Result()
    kinds = pricing.vehicle_types()
    columns = item_columns()
    _check_headings(headings, columns, result)
    unknown = [h for h in result.unused if _heading(h).startswith(_heading(PRICE_FOR))]
    if unknown:
        raise ImportProblem(f"The column {unknown[0]!r} is not one of your vehicle types. "
                            "Add it under Setup, Vehicle types, or correct the heading.")
    units = {value.lower(): value for value, _ in config.UOM_FORM_LIST if value}
    existing = {name.lower(): archived for name, archived in db.session.query(Item.name, Item.archived_dttm)}
    seen = {}
    ready = []
    for number, cells in table:
        row = _Row(number, cells, result)
        name = row.text('Name', 100, needed=True, shortest=2)
        description = row.text('Description', 255)
        quantity = row.number_('Quantity in stock', MAX_QUANTITY, places=4)
        cost = row.number_('Cost', MAX_AMOUNT)
        price = row.number_('Price', MAX_AMOUNT, needed=True)
        discount = row.number_('Discount %', Decimal(100))
        prices = {kind.id: row.number_(PRICE_FOR + kind.name, MAX_AMOUNT) for kind in kinds}
        unit = row.text('Unit', 20)
        if unit and unit.lower() not in units:
            row.problem(f"Unit {unit!r} is not one of the choices: use Piece, Liter, Bottle, Job and so on.")
        if name and name.lower() in seen:
            row.problem(f"{name} is already on row {seen[name.lower()]} of this file.")
        elif name:
            seen[name.lower()] = number
        if not row.ok:
            continue
        if name.lower() in existing:
            result.skipped.append((number, f"{name} is already on the Items page"
                                           f"{' (archived)' if existing[name.lower()] else ''}."))
            continue
        ready.append((Item(name=name, description=description,
                           unit_of_measure=units[unit.lower()] if unit else ('Job' if quantity is None else 'Piece'),
                           unit_cost=cost or 0, unit_price=price, discount_pct=discount or 0), quantity, prices))
    if not result.problems:
        for item, quantity, prices in ready:
            stock.set_count(item, quantity, user)       # saves it, with its opening stock
            pricing.set_prices(item, prices)
            result.count('service' if quantity is None else 'stock item')
        db.session.flush()
    return result


# ---------------------------------------------------------------------------
# Customers and vehicles: one row per vehicle
# ---------------------------------------------------------------------------

def import_customers(headings, table, user=None):
    result = Result()
    _check_headings(headings, CUSTOMER_COLUMNS, result)
    kinds = {kind.name.lower(): kind.id for kind in pricing.vehicle_types()}
    plates = {key for (key,) in db.session.query(Vehicle.plate_key)}
    people = {}         # (phone, name) -> Customer: the same person on several rows, or already in the system
    names_without_phone = set()
    for customer in Customer.query.all():
        phone = normalize_phone(customer.contact)
        if phone:
            people.setdefault((phone, customer.name.lower()), customer)
        else:
            names_without_phone.add(customer.name.lower())
    seen, ready = {}, []
    for number, cells in table:
        row = _Row(number, cells, result)
        name = row.text('Customer name', 100, needed=True, shortest=2)
        address = row.text('Address', 255)
        email = row.text('Email', 150)
        phone = normalize_phone(row.text('Phone', 30))
        if phone and not re.fullmatch(r'\d{9}', phone):
            row.problem(f"Phone {cells.get('phone')!r} should be 10 digits, like 0771234567.")
        if email:
            try:
                validate_email(email, check_deliverability=False)
            except EmailNotValidError:
                row.problem(f"Email {email!r} doesn't look right.")
        plate = normalize_plate(row.text('Vehicle number', 30))
        key = plate_key(plate)
        make, model, year = row.text('Make', 20), row.text('Model', 20), row.text('Year', 4)
        kind = row.text('Vehicle type', 30)
        if kind and kind.lower() not in kinds:
            row.problem(f"Vehicle type {kind!r} is not on your list (Setup, Vehicle types).")
        if year and not (year.isdigit() and 1950 <= int(year) <= 2100):
            row.problem(f"Year {year!r} should be four digits, like 2015.")
        if plate and (not key or not 4 <= len(plate) <= 8):
            row.problem(f"Vehicle number {plate!r} should be 4 to 8 characters, like CAB-1234.")
        elif plate and key in seen:
            row.problem(f"{plate} is already on row {seen[key]} of this file.")
        elif plate:
            seen[key] = number
        elif kind or make or model or year:
            row.problem("Vehicle number is empty, but the row has vehicle details.")
        if row.ok:
            ready.append((number, name, phone, address, email, plate, key, kind, make, model, year))
    if result.problems:
        return result
    for number, name, phone, address, email, plate, key, kind, make, model, year in ready:
        if plate and key in plates:
            result.skipped.append((number, f"{plate} is already registered."))
            continue
        customer = people.get((phone, name.lower())) if phone else None
        if not plate and (customer is not None or (not phone and name.lower() in names_without_phone)):
            result.skipped.append((number, f"{name} is already a customer."))
            continue
        if customer is None:
            customer = Customer(name=name, contact=phone, address=address, email=email)
            db.session.add(customer)
            db.session.flush()
            result.count('customer')
            if phone:
                people[(phone, name.lower())] = customer
        if plate:
            db.session.add(Vehicle(number=plate, make=make, model=model, year=year, owner_id=customer.id,
                                   vehicle_type_id=kinds[kind.lower()] if kind else None))
            result.count('vehicle')
    db.session.flush()
    return result


# ---------------------------------------------------------------------------
# Templates to fill in
# ---------------------------------------------------------------------------

ITEM_EXAMPLES = [
    ('Body wash', 'Outside wash and dry', 'Job', '', 0, 1000, ''),
    ('Engine oil 10W-30', '4 litre can', 'Can', 12, 7800, 9500, 5),
]
CUSTOMER_EXAMPLES = [
    ('Kamal Perera', '0771234567', 'Dunagaha', '', 'CAB-1234', '', 'Toyota', 'Axio', 2015),
    ('Kamal Perera', '0771234567', '', '', 'PB-4567', '', 'Toyota', 'Hiace', 2012),
]


def template(kind):
    """An .xlsx to fill in: an empty first sheet with the headings, examples and notes on the second."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    columns = item_columns() if kind == 'items' else CUSTOMER_COLUMNS
    examples = ITEM_EXAMPLES if kind == 'items' else CUSTOMER_EXAMPLES
    notes = {
        'items': ['Fill in the first sheet. This one is only for reference and is not read.',
                  'Name and Price are needed. The rest can be left empty.',
                  'Leave Quantity in stock empty for a service. Put 0 for a stock item you have none of.',
                  'A "Price for ..." column is only for vehicles charged differently. Empty = the normal price.'],
        'customers': ['Fill in the first sheet. This one is only for reference and is not read.',
                      'One row per vehicle. For someone with two vehicles, repeat the name and phone.',
                      'Customer name is needed. The rest can be left empty.',
                      'Vehicle types: ' + (', '.join(t.name for t in pricing.vehicle_types()) or 'none set up yet')],
    }[kind]
    book = Workbook()
    fill_in, example = book.active, book.create_sheet('Examples')
    fill_in.title = 'Fill in here'
    for sheet in (fill_in, example):
        sheet.append([name for name, _ in columns])
        for index, (name, needed) in enumerate(columns, 1):
            cell = sheet.cell(row=1, column=index)
            cell.font = Font(bold=True)
            if needed:
                cell.fill = PatternFill('solid', fgColor='FFE9A8')
            sheet.column_dimensions[get_column_letter(index)].width = max(14, len(name) + 4)
            if name in ('Phone', 'Vehicle number'):
                for line in range(2, 502 if sheet is fill_in else 5):     # as text, or Excel drops the leading 0
                    sheet.cell(row=line, column=index).number_format = '@'
        sheet.freeze_panes = 'A2'
    for number, values in enumerate(examples, 2):
        for index, value in enumerate(values, 1):
            example.cell(row=number, column=index, value=value if value != '' else None)
    for number, note in enumerate(notes, len(examples) + 4):
        example.cell(row=number, column=1, value=note)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()
