"""Running bill numbers, given when a bill is completed

invoice_head and item_invoice_head get invoice_no (INV-00001, SALE-00001 on
paper), unique and without gaps. document_counter holds the last number used
in each series. Bills completed before this get numbers in the order they
were completed, including ones voided afterwards.

Revision ID: 1b2c3d4e5f6a
Revises: 0a1b2c3d4e5f
Create Date: 2026-12-30
"""
from alembic import op
import sqlalchemy as sa


revision = '1b2c3d4e5f6a'
down_revision = '0a1b2c3d4e5f'
branch_labels = None
depends_on = None

SERIES = (('invoice_head', 'service'), ('item_invoice_head', 'item_sale'))


def upgrade():
    op.create_table(
        'document_counter',
        sa.Column('series', sa.String(20), primary_key=True),
        sa.Column('last_number', sa.Integer(), nullable=False),
    )
    for table, series in SERIES:
        op.add_column(table, sa.Column('invoice_no', sa.Integer(), nullable=True))
        op.execute(f"""
            UPDATE {table} SET invoice_no = numbered.n
            FROM (SELECT id, row_number() OVER (ORDER BY completed_dttm, id) AS n
                  FROM {table} WHERE completed_dttm IS NOT NULL OR doc_status = 'completed') AS numbered
            WHERE {table}.id = numbered.id
        """)
        op.create_unique_constraint(f'uq_{table}_invoice_no', table, ['invoice_no'])
        op.execute(f"INSERT INTO document_counter (series, last_number) "
                   f"SELECT '{series}', coalesce(max(invoice_no), 0) FROM {table}")


def downgrade():
    for table, _ in SERIES:
        op.drop_constraint(f'uq_{table}_invoice_no', table, type_='unique')
        op.drop_column(table, 'invoice_no')
    op.drop_table('document_counter')
