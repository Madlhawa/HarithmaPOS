"""Setup → Vehicle types: the kinds of vehicle the shop charges differently for."""
from flask import Blueprint, flash, render_template
from flask_wtf import FlaskForm
from sqlalchemy import func
from wtforms import IntegerField
from wtforms.validators import NumberRange, Optional

from harithmapos import db, pricing
from harithmapos.formfields import text_field
from harithmapos.models import ItemPrice, Vehicle, VehicleType
from harithmapos.permissions import owner_required
import harithmapos.views.utils as utils

vehicle_type_blueprint = Blueprint('vehicle_type_blueprint', __name__)


class VehicleTypeForm(FlaskForm):
    name = text_field("Name", max_length=30, required=True, min_length=2)
    position = IntegerField("Order in lists", validators=[Optional(), NumberRange(min=0, max=999)])


def _here():
    return utils.redirect_back('vehicle_type_blueprint.vehicle_types')


@vehicle_type_blueprint.route('/app/vehicle-types')
@owner_required
def vehicle_types():
    used = dict(db.session.query(Vehicle.vehicle_type_id, func.count()).group_by(Vehicle.vehicle_type_id).all())
    priced = dict(db.session.query(ItemPrice.vehicle_type_id, func.count()).group_by(ItemPrice.vehicle_type_id).all())
    return render_template('vehicle_type.html', title='Vehicle types', types=pricing.vehicle_types(),
                           used=used, priced=priced)


def _save(kind):
    form = VehicleTypeForm()
    if not form.validate_on_submit():
        utils.flash_form_errors(form)
        return _here()
    name = form.name.data
    taken = VehicleType.query.filter(func.lower(VehicleType.name) == name.lower())
    if kind.id is not None:
        taken = taken.filter(VehicleType.id != kind.id)
    if taken.first():
        flash(f"{name} is already on the list.", category='warning')
        return _here()
    kind.name = name
    if form.position.data is not None:
        kind.position = form.position.data
    elif kind.id is None:
        kind.position = (db.session.query(func.max(VehicleType.position)).scalar() or 0) + 1
    db.session.add(kind)
    db.session.commit()
    flash(f"{name} saved.", category='success')
    return _here()


@vehicle_type_blueprint.route('/app/vehicle-types/create', methods=['POST'])
@owner_required
def insert_vehicle_type():
    return _save(VehicleType())


@vehicle_type_blueprint.route('/app/vehicle-types/<int:type_id>/update', methods=['POST'])
@owner_required
def update_vehicle_type(type_id):
    return _save(db.get_or_404(VehicleType, type_id))


@vehicle_type_blueprint.route('/app/vehicle-types/<int:type_id>/delete', methods=['POST'])
@owner_required
def delete_vehicle_type(type_id):
    kind = db.get_or_404(VehicleType, type_id)
    utils.delete_record(kind, kind.name, blockers=[
        (Vehicle.query.filter_by(vehicle_type_id=kind.id).count(), 'vehicles'),
        (ItemPrice.query.filter_by(vehicle_type_id=kind.id).count(), 'item prices'),
    ])
    return _here()
