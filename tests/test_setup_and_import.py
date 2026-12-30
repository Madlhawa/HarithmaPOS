"""The setup checklist, and importing items and customers from a spreadsheet."""
import io

import pytest
from openpyxl import Workbook, load_workbook

from harithmapos import db, importer, pricing
from harithmapos.models import Customer, Employee, Item, StockMovement, Vehicle, VehicleType, WashBay


@pytest.fixture
def van(app):
    with app.app_context():
        kind = VehicleType(name='Van', position=1)
        db.session.add(kind)
        db.session.commit()
        return kind.id


def _xlsx(*rows):
    book, out = Workbook(), io.BytesIO()
    for row in rows:
        book.active.append(row)
    book.save(out)
    return out.getvalue()


def _send(client, kind, data, name='list.xlsx', save=True):
    return client.post(f'/app/import/{kind}', content_type='multipart/form-data', follow_redirects=True, data={
        'file': (io.BytesIO(data), name), ('save' if save else 'check'): '1'}).get_data(as_text=True)


ITEMS = [['Name', 'Unit', 'Quantity in stock', 'Cost', 'Price', 'Price for Van'],
         ['Body wash', None, None, None, 1000, 1500],
         ['Oil filter', 'piece', 12, '850.50', 'Rs. 1,250', None]]


def test_items_with_stock_and_vehicle_prices(app, owner, van):
    assert '1 service and 1 stock item added' in _send(owner, 'items', _xlsx(*ITEMS))
    with app.app_context():
        wash, oil = Item.query.filter_by(name='Body wash').one(), Item.query.filter_by(name='Oil filter').one()
        assert not wash.tracks_stock and wash.unit_of_measure == 'Job'
        assert pricing.price_for(wash, van) == 1500 and pricing.price_for(wash) == 1000
        assert (oil.quantity, oil.unit_cost, oil.unit_price, oil.unit_of_measure) == (12, importer.Decimal('850.50'), 1250, 'Piece')
        assert not oil.prices and StockMovement.query.filter_by(item_id=oil.id, kind='opening').one().change == 12


def test_checking_saves_nothing(app, owner, van):
    page = _send(owner, 'items', _xlsx(*ITEMS), save=False)
    assert 'Nothing has been saved yet' in page and '1 service and 1 stock item' in page
    with app.app_context():
        assert Item.query.count() == 1


def test_one_bad_row_saves_nothing_and_every_problem_is_listed(app, owner, van):
    page = _send(owner, 'items', _xlsx(*ITEMS, ['Wax', 'bucket', 1, 1, 'lots', None], [None, None, None, None, -5, None],
                                       ['body WASH', None, None, None, 10, None]))
    for text in ('Unit &#39;bucket&#39;', 'Price: &#39;lots&#39; is not a number', 'Name is empty', 'Price must be between',
                 'already on row 2'):
        assert text in page, text
    with app.app_context():
        assert Item.query.count() == 1


def test_sending_a_file_twice_changes_nothing(app, owner, van):
    _send(owner, 'items', _xlsx(*ITEMS))
    changed = [ITEMS[0], ['Body wash', None, None, None, 9999, None]]
    assert '1 already there' in _send(owner, 'items', _xlsx(*changed))
    with app.app_context():
        assert Item.query.filter_by(name='Body wash').one().unit_price == 1000


CUSTOMERS = [['Customer name', 'Phone', 'Vehicle number', 'Vehicle type', 'Make', 'Year', 'Notes'],
             ['Nimal Silva', 771112223, 'cab-1111', 'van', 'Toyota', 2015, 'vip'],
             ['Nimal Silva', '077 111 2223', 'CAB 2222', None, None, None, None],
             ['Kamal Perera', '0771234567', 'KP-3333', None, None, None, None],
             ['No Car', None, None, None, None, None, None]]


def test_customers_and_vehicles(app, owner, van):
    with app.app_context():
        Customer.query.one().contact = '771234567'          # as the app stores it
        db.session.commit()
    assert 'Not read: Notes' in _send(owner, 'customers', _xlsx(*CUSTOMERS), save=False)
    assert '2 customers and 3 vehicles added' in _send(owner, 'customers', _xlsx(*CUSTOMERS))
    with app.app_context():
        nimal = Customer.query.filter_by(name='Nimal Silva').one()
        assert nimal.contact == '771112223' and {v.number for v in nimal.vehicles} == {'CAB-1111', 'CAB 2222'}
        assert Vehicle.with_plate('CAB1111').vehicle_type_id == van and Vehicle.with_plate('CAB1111').year == '2015'
        assert Vehicle.with_plate('KP-3333').owner.name == 'Kamal Perera' and Customer.query.count() == 3
    assert '4 already there' in _send(owner, 'customers', _xlsx(*CUSTOMERS))


def test_customer_problems(app, owner, van):
    page = _send(owner, 'customers', _xlsx(CUSTOMERS[0], ['A B', '12', 'X', 'Tank', None, 15, None],
                                           ['C D', None, 'AAA-1111', None, None, None, None],
                                           ['E F', None, 'aaa1111', None, None, None, None], ['G H', None, None, None, 'Audi', None, None]))
    for text in ('should be 10 digits', 'not on your list', 'four digits', '4 to 8 characters', 'already on row 3', 'Vehicle number is empty'):
        assert text in page, text
    with app.app_context():
        assert Customer.query.count() == 1 and Vehicle.query.count() == 0


def test_csv_files_work_too(app, owner):
    _send(owner, 'items', '\ufeffname;PRICE\nVacuum;500\n'.encode(), name='list.csv')
    with app.app_context():
        assert Item.query.filter_by(name='Vacuum').one().unit_price == 500


@pytest.mark.parametrize('name, data, message', [
    ('a.xls', b'x', 'old Excel file'), ('a.pdf', b'x', 'Choose an Excel file'), ('a.xlsx', b'not a zip', 'could not be read'),
    ('a.csv', b'', 'The file is empty'), ('a.csv', b'Name,Price\n', 'nothing under the headings'),
    ('a.csv', b'Name,Cost\nWash,5\n', 'must have the column'), ('a.csv', b'Name,Price,Price\nWash,5,6\n', 'there twice'),
    ('a.csv', b'Name,Price,Price for Truck\nWash,5,6\n', 'not one of your vehicle types'),
    ('a.csv', b'Name,Price\n' + b'Wash,5\n' * 2001, 'more than 2,000 rows'), ('a.csv', b'x' * (2 * 1024 * 1024 + 1), 'larger than 2 MB'),
])
def test_files_that_cannot_be_used(app, owner, name, data, message):
    page = _send(owner, 'items', data, name=name)
    assert message in page and 'Nothing was saved' in page
    with app.app_context():
        assert Item.query.count() == 1


@pytest.mark.parametrize('kind', ['items', 'customers'])
def test_the_template_and_its_own_examples_import(app, owner, van, kind):
    book = load_workbook(io.BytesIO(owner.get(f'/app/import/{kind}/template').data))
    assert 'nothing under the headings' in _send(owner, kind, owner.get(f'/app/import/{kind}/template').data)
    rows = [[c.value for c in row] for row in book['Examples'].iter_rows(max_row=3)]
    assert rows[0] == [c.value for c in book.worksheets[0][1]]
    assert 'The file is fine' in _send(owner, kind, _xlsx(*rows), save=False)


def test_the_checklist_shows_what_is_left(app, owner, staff):
    page = owner.get('/app/setup').get_data(as_text=True)
    assert page.count('>Needed<') == 3 and 'before the first bill' in page     # bays, employees, services
    assert 'Open the setup checklist' in owner.get('/app/dashboard').get_data(as_text=True)
    with app.app_context():
        db.session.add_all([WashBay(name='Bay 1'), Employee(name='Ruwan'), Item(name='Wash', unit_price=1, unit_cost=0)])
        db.session.commit()
    page = owner.get('/app/setup').get_data(as_text=True)
    assert '>Needed<' not in page and 'is in place' in page


def test_owners_only(app, staff):
    for url in ('/app/setup', '/app/import/items', '/app/import/items/template'):
        assert staff.get(url).status_code in (302, 403)
    _send(staff, 'items', _xlsx(['Name', 'Price'], ['Free wash', 0]))
    with app.app_context():
        assert Item.query.count() == 1
