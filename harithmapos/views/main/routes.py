from flask import Blueprint, render_template

main_blueprint = Blueprint('main_blueprint', __name__)


@main_blueprint.route("/", methods=['GET'])
def home():
    return render_template('index.html', title='Home')


@main_blueprint.route("/privacy", methods=['GET'])
def privacy():
    """What the shop keeps about customers and why. Public; also the privacy link Google asks for."""
    return render_template('privacy.html', title='Privacy')
