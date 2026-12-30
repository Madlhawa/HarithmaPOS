import logging

from sqlalchemy.exc import IntegrityError
from flask import Blueprint, abort, flash, request
from flask_login import login_required

from harithmapos import db, pricing
from harithmapos.models import Customer, InvoiceHead, Vehicle, VehicleType
from harithmapos.timeutils import utcnow
from harithmapos.views.vehicle.forms import VehicleForm
from harithmapos.permissions import owner_required

import harithmapos.views.utils as utils

logger = logging.getLogger(__name__)

vehicle_blueprint = Blueprint('vehicle_blueprint', __name__)

REPRICED = " The items on its open invoice now have the price for that type."


@vehicle_blueprint.route('/app/insert_vehicle/', methods=['POST'])
@login_required
def insert_vehicle():
    form = VehicleForm()
    if form.validate_on_submit():
        owner = db.session.get(Customer, form.owner_id.data)
        duplicate = Vehicle.with_plate(form.number.data)
        if owner is None:
            flash("Choose the owner from the list.", category='danger')
        elif duplicate:
            flash(utils.plate_taken_message(duplicate), category='warning')
        else:
            try:
                db.session.add(Vehicle(
                    number=form.number.data,
                    make=form.make.data,
                    model=form.model.data,
                    year=str(form.year.data) if form.year.data else None,
                    owner_id=owner.id,
                    vehicle_type_id=pricing.valid_type_id(request.form.get('vehicle_type_id')),
                ))
                db.session.commit()
                flash(f"{form.number.data} added for {owner.name}.", category='success')
            except IntegrityError:
                db.session.rollback()       # someone registered the same plate a moment ago
                flash(f"{form.number.data} is already registered.", category='warning')
            except Exception:
                db.session.rollback()
                logger.exception("Could not add vehicle")
                flash("The vehicle could not be added. Please try again.", category='danger')
    else:
        utils.flash_form_errors(form)
    return utils.redirect_back('customer_blueprint.customer')


@vehicle_blueprint.route('/app/vehicle/<int:vehicle_id>/update', methods=['POST'])
@login_required
def update_vehicle(vehicle_id):
    vehicle = db.session.get(Vehicle, vehicle_id) or abort(404)
    form = VehicleForm()
    if form.validate_on_submit():
        owner = db.session.get(Customer, form.owner_id.data)
        duplicate = Vehicle.with_plate(form.number.data, except_id=vehicle.id)
        if owner is None:
            flash("Choose the owner from the list.", category='danger')
        elif duplicate:
            flash(utils.plate_taken_message(duplicate), category='warning')
        else:
            try:
                vehicle.number = form.number.data
                vehicle.make = form.make.data
                vehicle.model = form.model.data
                vehicle.year = str(form.year.data) if form.year.data else None
                vehicle.owner_id = owner.id
                vehicle.update_dttm = utcnow()
                repriced = 0
                if 'vehicle_type_id' in request.form:
                    repriced = pricing.set_vehicle_type(vehicle, pricing.valid_type_id(request.form['vehicle_type_id']))
                db.session.commit()
                flash(f"{vehicle.number} saved.{REPRICED if repriced else ''}", category='success')
            except IntegrityError:
                db.session.rollback()
                flash(f"{form.number.data} is already registered.", category='warning')
            except Exception:
                db.session.rollback()
                logger.exception("Could not update vehicle %s", vehicle_id)
                flash("The vehicle could not be saved. Please try again.", category='danger')
    else:
        utils.flash_form_errors(form)
    return utils.redirect_back('customer_blueprint.customer')


@vehicle_blueprint.route('/app/vehicle/<int:vehicle_id>/type', methods=['POST'])
@login_required
def set_vehicle_type(vehicle_id):
    """The type picked on a service invoice: saved on the vehicle, and the open bill gets its prices."""
    vehicle = db.session.get(Vehicle, vehicle_id) or abort(404)
    type_id = pricing.valid_type_id(request.form.get('vehicle_type_id'))
    if type_id is None:
        flash("Choose the kind of vehicle.", category='warning')
    else:
        repriced = pricing.set_vehicle_type(vehicle, type_id)
        vehicle.update_dttm = utcnow()
        db.session.commit()
        flash(f"{vehicle.number} is now: {db.session.get(VehicleType, type_id).name}.{REPRICED if repriced else ''}",
              category='success')
    return utils.redirect_back('customer_blueprint.customer')


@vehicle_blueprint.route('/app/delete_vehicle/<int:vehicle_id>', methods=['POST'])
@owner_required
def delete_vehicle(vehicle_id):
    vehicle = db.session.get(Vehicle, vehicle_id) or abort(404)
    utils.delete_record(vehicle, vehicle.number, blockers=[
        (InvoiceHead.query.filter(InvoiceHead.vehicle_id == vehicle.id).count(), 'service invoices'),
    ])
    return utils.redirect_back('customer_blueprint.customer')
