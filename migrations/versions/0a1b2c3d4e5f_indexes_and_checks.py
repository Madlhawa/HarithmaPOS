"""Indexes for the lists and reports, and rules the database keeps itself

Until now only primary keys, statuses and payment links were indexed. These
cover finding a customer's or vehicle's invoices, a bill's lines, an item's
sales, a date range and a phone number.

Checks: stock can't go below zero, a line's quantity is above zero, and a
line's discount is between nothing and its price.

Revision ID: 0a1b2c3d4e5f
Revises: 9c0d1e2f3a4b
Create Date: 2026-12-30
"""
from alembic import op


revision = '0a1b2c3d4e5f'
down_revision = '9c0d1e2f3a4b'
branch_labels = None
depends_on = None

INDEXES = [
    ('invoice_head', 'customer_id'), ('invoice_head', 'vehicle_id'), ('invoice_head', 'created_dttm'),
    ('invoice_detail', 'invoice_head_id'), ('invoice_detail', 'item_id'),
    ('invoice_status_log', 'invoice_id'),
    ('item_invoice_head', 'customer_id'), ('item_invoice_head', 'created_dttm'),
    ('item_invoice_detail', 'item_invoice_head_id'), ('item_invoice_detail', 'item_id'),
    ('purchase_order_head', 'supplier_id'),
    ('purchase_order_detail', 'purchase_order_head_id'), ('purchase_order_detail', 'item_id'),
    ('vehicle', 'owner_id'), ('customer', 'contact'),
]
CHECKS = [
    ('item', 'ck_item_quantity_not_negative', 'quantity >= 0'),
    ('invoice_detail', 'ck_invoice_detail_quantity', 'quantity > 0'),
    ('invoice_detail', 'ck_invoice_detail_discount', 'discount_amount >= 0 AND discount_amount <= total_price'),
    ('item_invoice_detail', 'ck_item_invoice_detail_quantity', 'quantity > 0'),
    ('item_invoice_detail', 'ck_item_invoice_detail_discount', 'discount_amount >= 0 AND discount_amount <= total_price'),
    ('purchase_order_detail', 'ck_purchase_order_detail_quantity', 'quantity > 0'),
]


def upgrade():
    for table, column in INDEXES:
        op.create_index(f'ix_{table}_{column}', table, [column])
    for table, name, rule in CHECKS:
        op.create_check_constraint(name, table, rule)


def downgrade():
    for table, name, _ in CHECKS:
        op.drop_constraint(name, table, type_='check')
    for table, column in INDEXES:
        op.drop_index(f'ix_{table}_{column}', table_name=table)
