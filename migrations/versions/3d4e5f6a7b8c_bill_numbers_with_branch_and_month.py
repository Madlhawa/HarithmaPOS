"""Bill numbers with the branch and month: INV-HW1-2701-00001

Replaces the plain running numbers from 1b2c3d4e5f6a before any real bill
had one. bill_number holds the whole number; service invoices and item sales
share one sequence per month (Colombo time, by completion). document_counter
now has one row per branch and month. Bills completed earlier are numbered
the same way, with the branch code saved in Settings, or HW1.

Revision ID: 3d4e5f6a7b8c
Revises: 2c3d4e5f6a7b
Create Date: 2026-12-30
"""
from alembic import op
import sqlalchemy as sa


revision = '3d4e5f6a7b8c'
down_revision = '2c3d4e5f6a7b'
branch_labels = None
depends_on = None

TABLES = (('invoice_head', 'service'), ('item_invoice_head', 'item_sale'))


def upgrade():
    for table, _ in TABLES:
        op.drop_constraint(f'uq_{table}_invoice_no', table, type_='unique')
        op.add_column(table, sa.Column('bill_number', sa.String(30), nullable=True))
    op.execute("""
        CREATE TEMPORARY TABLE numbered ON COMMIT DROP AS
        SELECT source, id, month, row_number() OVER (PARTITION BY month ORDER BY at, source, id) AS n
        FROM (SELECT source, id, at, to_char(at AT TIME ZONE 'Asia/Colombo', 'YYMM') AS month
              FROM (SELECT 'service' AS source, id, coalesce(completed_dttm, created_dttm) AS at
                    FROM invoice_head WHERE invoice_no IS NOT NULL
                    UNION ALL
                    SELECT 'item_sale', id, coalesce(completed_dttm, created_dttm)
                    FROM item_invoice_head WHERE invoice_no IS NOT NULL) AS bills) AS dated
    """)
    for table, source in TABLES:
        op.execute(f"""
            UPDATE {table} SET bill_number = 'INV-'
                || coalesce((SELECT nullif(value, '') FROM setting WHERE key = 'branch_code'), 'HW1')
                || '-' || numbered.month || '-' || lpad(numbered.n::text, 5, '0')
            FROM numbered WHERE numbered.source = '{source}' AND numbered.id = {table}.id
        """)
        op.drop_column(table, 'invoice_no')
        op.create_unique_constraint(f'uq_{table}_bill_number', table, ['bill_number'])
    op.execute("DELETE FROM document_counter")
    op.execute("INSERT INTO document_counter (series, last_number) "
               "SELECT '1:' || month, max(n) FROM numbered GROUP BY month")


def downgrade():
    op.execute("DELETE FROM document_counter")
    for table, series in TABLES:
        op.add_column(table, sa.Column('invoice_no', sa.Integer(), nullable=True))
        op.execute(f"""
            UPDATE {table} SET invoice_no = numbered.n
            FROM (SELECT id, row_number() OVER (ORDER BY completed_dttm, id) AS n
                  FROM {table} WHERE bill_number IS NOT NULL) AS numbered
            WHERE {table}.id = numbered.id
        """)
        op.execute(f"INSERT INTO document_counter (series, last_number) "
                   f"SELECT '{series}', coalesce(max(invoice_no), 0) FROM {table}")
        op.drop_constraint(f'uq_{table}_bill_number', table, type_='unique')
        op.drop_column(table, 'bill_number')
        op.create_unique_constraint(f'uq_{table}_invoice_no', table, ['invoice_no'])
