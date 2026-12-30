"""Shared test setup: an app on an empty database with one owner and one staff user.

By default each test gets its own in-memory SQLite database. With
HARITHMA_TEST_DATABASE_URI set to a PostgreSQL database whose name ends in
_test, the same tests run there instead, on tables built by the migrations
(so the migrations, the payment trigger and row locks are tested too).
GitHub Actions runs both. Everything in that database is wiped.
"""
import os
import sys

# Make "import harithmapos" work when running pytest from the repository root.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Also make "from conftest import ..." work in the test files.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


import pytest
from jinja2 import BytecodeCache

os.environ.setdefault('HARITHMA_SECRET_KEY', 'test-secret')

from harithmapos import create_app, db, bcrypt, config  # noqa: E402
from harithmapos.config import Config  # noqa: E402
from harithmapos.models import User, Customer, Item, Supplier  # noqa: E402

PASSWORD = 'password123'
POSTGRES_URI = os.environ.get('HARITHMA_TEST_DATABASE_URI') or None
if POSTGRES_URI and not POSTGRES_URI.split('?')[0].endswith('_test'):
    raise RuntimeError("HARITHMA_TEST_DATABASE_URI must name a database ending in _test: the tests wipe it.")


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = 'test-secret'
    SQLALCHEMY_DATABASE_URI = POSTGRES_URI or 'sqlite://'
    WTF_CSRF_ENABLED = False
    BCRYPT_LOG_ROUNDS = 4          # the real 12 rounds took most of the test time


@pytest.fixture(scope='session')
def _postgres_schema():
    """Build the PostgreSQL test database from nothing by running every migration, once."""
    if not POSTGRES_URI:
        return
    from flask_migrate import upgrade
    app = create_app(TestConfig)
    with app.app_context():
        with db.engine.begin() as connection:
            connection.exec_driver_sql('DROP SCHEMA public CASCADE')
            connection.exec_driver_sql('CREATE SCHEMA public')
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        upgrade(directory=os.path.join(root, 'migrations'))
        db.engine.dispose()


class _MemoryBytecodeCache(BytecodeCache):
    """Compile each template once for the whole run instead of once per test (most of the test time)."""
    code = {}

    def load_bytecode(self, bucket):
        checksum, code = self.code.get(bucket.key, (None, None))
        if checksum == bucket.checksum:
            bucket.bytecode_from_string(code)

    def dump_bytecode(self, bucket):
        self.code[bucket.key] = (bucket.checksum, bucket.bytecode_to_string())


def _empty_tables():
    """Wipe what the last test wrote and start the ids at 1 again. Only the tables it used: wiping all is slow."""
    with db.engine.begin() as connection:
        connection.exec_driver_sql('SET LOCAL synchronous_commit TO off')
        used = {row[0].removesuffix('_id_seq') for row in connection.exec_driver_sql(
            "SELECT sequencename FROM pg_sequences WHERE schemaname = 'public' AND last_value IS NOT NULL")}
        names = [table.name for table in db.metadata.sorted_tables
                 if table.name in used or 'id' not in table.c]
        if names:
            connection.exec_driver_sql(
                'TRUNCATE ' + ', '.join(f'"{name}"' for name in names) + ' RESTART IDENTITY CASCADE')


@pytest.fixture
def app(_postgres_schema):
    app = create_app(TestConfig)
    app.jinja_env.bytecode_cache = _MemoryBytecodeCache()
    with app.app_context():
        if POSTGRES_URI:
            _empty_tables()
        else:
            db.create_all()
        hashed = bcrypt.generate_password_hash(PASSWORD).decode('utf-8')
        db.session.add_all([
            User(name='Olivia Owner', email='owner@example.com', password=hashed, role=config.ROLE_OWNER),
            User(name='Sam Staff', email='staff@example.com', password=hashed, role=config.ROLE_STAFF),
            Customer(name='Kamal Perera', contact='0771234567'),
            Item(name='Engine oil', unit_of_measure='L', quantity=10, unit_cost=1500, unit_price=2000),
            Supplier(name='Oil Depot'),
        ])
        db.session.commit()
    # No app context stays open during the test: each request gets its own,
    # otherwise the signed-in user is cached between the two clients.
    yield app
    with app.app_context():
        db.session.remove()
        if POSTGRES_URI:
            db.engine.dispose()
        else:
            db.drop_all()


def sign_in(app, email):
    client = app.test_client()
    response = client.post('/app/login', data={'email': email, 'password': PASSWORD})
    assert response.status_code == 302, "sign-in should redirect"
    return client


@pytest.fixture
def owner(app):
    return sign_in(app, 'owner@example.com')


@pytest.fixture
def staff(app):
    return sign_in(app, 'staff@example.com')


