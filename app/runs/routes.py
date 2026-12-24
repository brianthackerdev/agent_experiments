from datetime import timezone

from flask import g, jsonify, request

from app.auth.decorators import token_required
from app.auth.routes import validation_error
from app.models import ExperimentRun, User
from app.runs import runs_bp
from extensions import db


def run_to_dict(run):
    created_at = run.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return {
        "id": run.id,
        "user_id": run.user_id,
        "task": run.task,
        "prompt": run.prompt,
        "configuration": run.configuration,
        "outcome": run.outcome,
        "failures": run.failures,
        "created_at": created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


@runs_bp.post("")
@token_required
def create_run():
    if db.session.get(User, g.current_user_id) is None:
        return jsonify({"code": "UNAUTHORIZED", "message": "Account no longer exists."}), 401

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return validation_error({"body": ["A JSON object is required."]})

    allowed = {"task", "prompt", "configuration", "outcome", "failures"}
    errors = {}
    unknown = sorted(set(data) - allowed)
    if unknown:
        errors["body"] = [f"Unknown fields: {', '.join(unknown)}."]
    for field in ("task", "prompt"):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            errors[field] = ["A non-empty string is required."]
    configuration = data.get("configuration")
    if configuration is not None and not isinstance(configuration, dict):
        errors["configuration"] = ["Must be a JSON object or null."]
    for field in ("outcome", "failures"):
        if data.get(field) is not None and not isinstance(data[field], str):
            errors[field] = ["Must be a string or null."]
    if errors:
        return validation_error(errors)

    run = ExperimentRun(
        user_id=g.current_user_id,
        task=data["task"],
        prompt=data["prompt"],
        configuration=configuration,
        outcome=data.get("outcome"),
        failures=data.get("failures"),
    )
    db.session.add(run)
    db.session.commit()
    return jsonify(run_to_dict(run)), 201


@runs_bp.get("")
@token_required
def list_runs():
    if db.session.get(User, g.current_user_id) is None:
        return jsonify({"code": "UNAUTHORIZED", "message": "Account no longer exists."}), 401

    runs = db.session.execute(
        db.select(ExperimentRun).filter_by(user_id=g.current_user_id)
    ).scalars().all()
    return jsonify([run_to_dict(run) for run in runs]), 200


@runs_bp.get("/<int:run_id>")
@token_required
def get_run(run_id):
    if db.session.get(User, g.current_user_id) is None:
        return jsonify({
            "code": "UNAUTHORIZED",
            "message": "Account no longer exists.",
        }), 401

    run = db.session.get(ExperimentRun, run_id)
    if run is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "Experiment run not found.",
        }), 404

    return jsonify(run_to_dict(run)), 200
