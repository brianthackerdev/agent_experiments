from flask import Blueprint

runs_bp = Blueprint("runs", __name__, url_prefix="/runs")

from app.runs import routes
