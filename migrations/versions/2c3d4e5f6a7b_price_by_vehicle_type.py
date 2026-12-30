"""Prices by vehicle type

vehicle_type is the owner's list (starts with five common ones). A vehicle
may have a type, and an item may have its own price for some types; without
one its normal price applies.

Revision ID: 2c3d4e5f6a7b
Revises: 1b2c3d4e5f6a
Create Date: 2026-12-30
"""
from alembic import op
import sqlalchemy as sa


revision = '2c3d4e5f6a7b'
down_revision = '1b2c3d4e5f6a'
branch_labels = None
depends_on = None

STARTING_TYPES = ('Motorbike', 'Three-wheeler', 'Car', 'Van', 'SUV')


def upgrade():
    types = op.create_table(
        'vehicle_type',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(30), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.UniqueConstraint('name', name='uq_vehicle_type_name'),
    )
    op.bulk_insert(types, [{'name': name, 'position': n} for n, name in enumerate(STARTING_TYPES, 1)])
    op.create_table(
        'item_price',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('item_id', sa.Integer(), sa.ForeignKey('item.id', ondelete='CASCADE'), nullable=False),
        sa.Column('vehicle_type_id', sa.Integer(), sa.ForeignKey('vehicle_type.id'), nullable=False),
        sa.Column('unit_price', sa.Numeric(10, 2), nullable=False),
        sa.UniqueConstraint('item_id', 'vehicle_type_id', name='uq_item_price_item_type'),
        sa.CheckConstraint('unit_price >= 0', name='ck_item_price_not_negative'),
    )
    op.add_column('vehicle', sa.Column('vehicle_type_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_vehicle_vehicle_type', 'vehicle', 'vehicle_type', ['vehicle_type_id'], ['id'])


def downgrade():
    op.drop_constraint('fk_vehicle_vehicle_type', 'vehicle', type_='foreignkey')
    op.drop_column('vehicle', 'vehicle_type_id')
    op.drop_table('item_price')
    op.drop_table('vehicle_type')
