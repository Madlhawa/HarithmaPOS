"""Setup → Checklist: what is left before the first bill, and importing lists from a spreadsheet. Owners only."""
import io
import logging

from flask import Blueprint, abort, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user

from harithmapos import config, db, importer
from harithmapos import settings as app_settings
from harithmapos.models import Customer, Employee, Item, User, VehicleType, WashBay
from harithmapos.permissions import owner_required
from harithmapos.views.utils import sms_ready

logger = logging.getLogger(__name__)
setup_blueprint = Blueprint('setup_blueprint', __name__)

KINDS = {
    'items': ('items and services', importer.import_items, 'item_blueprint.item'),
    'customers': ('customers and vehicles', importer.import_customers, 'customer_blueprint.customer'),
}


def steps():
    """The checklist: dicts with title, why, link, label, done, needed, count, and importing (a kind) if it can be imported."""
    def step(title, why, endpoint, done, needed=False, count=None, importing=None, anchor=None):
        return {'title': title, 'why': why, 'url': url_for(endpoint, _anchor=anchor), 'done': bool(done),
                'needed': needed, 'count': count, 'importing': importing}
    current = Item.query.filter(~Item.is_archived)
    services, goods = current.filter(Item.quantity.is_(None)).count(), current.filter(Item.quantity.isnot(None)).count()
    bays, employees = WashBay.query.count(), Employee.query.filter(Employee.active.is_(True)).count()
    kinds = VehicleType.query.count()
    customers = Customer.query.filter(Customer.id > 0, ~Customer.is_archived).count()
    staff = User.query.filter_by(role=config.ROLE_STAFF, active=True).count()
    return [
        step('Wash bays', 'Each bay or lift a vehicle can be worked on in.', 'washbay_blueprint.washbay', bays, True, bays),
        step('Employees', 'Who does the work. Jobs, attendance and pay are recorded against them.',
             'employee_blueprint.employee', employees, True, employees),
        step('Vehicle types', 'The kinds of vehicle you charge differently for. Check the list before you enter prices.',
             'vehicle_type_blueprint.vehicle_types', kinds, False, kinds),
        step('Services and prices', 'What you charge for: washes, vacuuming, oil change labour.',
             'item_blueprint.item', services, True, services, 'items'),
        step('Stock items', 'What you sell from the shelf, with how many you have now.',
             'item_blueprint.item', goods, False, goods, 'items'),
        step('Business phone', 'Printed on receipts, with the name and address.',
             'settings_blueprint.settings', app_settings.get('business_phone'), anchor='business'),
        step('Counter staff sign-in', 'Staff can run the counter but not see costs, pay or reports.',
             'user_blueprint.users', staff, False, staff),
        step('SMS', 'Texts customers when their vehicle is started and ready.'
             + (' Always off on the dev site.' if config.IS_DEV_SITE else ''),
             'settings_blueprint.settings', sms_ready(), anchor='sms'),
        step('Customers and vehicles', 'Only if you already have a list. New ones are added as they come in.',
             'customer_blueprint.customer', customers, False, customers, 'customers'),
    ]


@setup_blueprint.route('/app/setup')
@owner_required
def checklist():
    found = steps()
    return render_template('setup.html', title='Setup checklist', steps=found,
                           ready=all(s['done'] for s in found if s['needed']))


@setup_blueprint.route('/app/import/<kind>/template')
@owner_required
def import_template(kind):
    if kind not in KINDS:
        abort(404)
    return send_file(io.BytesIO(importer.template(kind)), as_attachment=True, download_name=f'harithma-{kind}.xlsx',
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


@setup_blueprint.route('/app/import/<kind>', methods=['GET', 'POST'])
@owner_required
def import_list(kind):
    if kind not in KINDS:
        abort(404)
    label, run, page = KINDS[kind]
    result = problem = None
    checking = 'save' not in request.form
    if request.method == 'POST':
        upload = request.files.get('file')
        try:
            if upload is None or not upload.filename:
                raise importer.ImportProblem("Choose the file first.")
            headings, table = importer.read_table(upload.filename, upload.read(importer.MAX_BYTES + 1))
            result = run(headings, table, current_user)
            if result.problems or checking:
                db.session.rollback()
            else:
                db.session.commit()
                skipped = f" {len(result.skipped)} already there, left as they were." if result.skipped else ''
                flash(f"{result.summary or 'Nothing new'} added.{skipped}", category='success' if result.added else 'info')
                return redirect(url_for(page))
        except importer.ImportProblem as exc:
            db.session.rollback()
            problem = str(exc)
        except Exception:
            db.session.rollback()
            logger.exception("Could not import %s", kind)
            problem = "The file could not be imported, and nothing was saved. Please try again."
    return render_template('import.html', title=f"Import {label}", kind=kind, label=label, back=url_for(page),
                           result=result, problem=problem,
                           columns=importer.item_columns() if kind == 'items' else importer.CUSTOMER_COLUMNS)
