from datetime import timezone

from flask import g, jsonify, request

from app.auth.decorators import token_required
from app.errors import validation_error
from app.models import ExperimentRun, User
from app.runs import runs_bp
from app.runs.validation import validate_run_payload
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


def get_owned_run_or_error(run_id):
    run = db.session.get(ExperimentRun, run_id)
    if run is None:
        return None, (jsonify({
            "code": "NOT_FOUND",
            "message": "Experiment run not found.",
        }), 404)
    if run.user_id != g.current_user_id:
        return None, (jsonify({
            "code": "FORBIDDEN",
            "message": "You do not have permission to access this experiment run.",
        }), 403)
    return run, None


@runs_bp.post("")
@token_required
def create_run():
    if db.session.get(User, g.current_user_id) is None:
        return jsonify({"code": "UNAUTHORIZED", "message": "Account no longer exists."}), 401

    data = request.get_json(silent=True)
    validated, errors = validate_run_payload(data, partial=False)
    if errors:
        return validation_error(errors)

    run = ExperimentRun(user_id=g.current_user_id, **validated)
    db.session.add(run)
    db.session.commit()
    return jsonify(run_to_dict(run)), 201


@runs_bp.get("")
@token_required
def list_runs():
    if db.session.get(User, g.current_user_id) is None:
        return jsonify({
            "code": "UNAUTHORIZED",
            "message": "Account no longer exists.",
        }), 401

    errors = {}
    values = {}
    for name, default in (("page", "1"), ("per_page", "20")):
        try:
            value = int(request.args.get(name, default))
        except (ValueError, TypeError):
            errors[name] = ["Must be an integer."]
            continue
        if value < 1:
            errors[name] = ["Must be at least 1."]
        elif name == "per_page" and value > 50:
            errors[name] = ["Must be at most 50."]
        else:
            values[name] = value
    if errors:
        return validation_error(errors)

    page = values["page"]
    per_page = values["per_page"]
    total = db.session.execute(
        db.select(db.func.count(ExperimentRun.id)).where(
            ExperimentRun.user_id == g.current_user_id
        )
    ).scalar_one()
    pages = (total + per_page - 1) // per_page

    runs = []
    if page <= pages:
        runs = db.session.execute(
            db.select(ExperimentRun)
            .filter_by(user_id=g.current_user_id)
            .order_by(ExperimentRun.id.asc())
            .limit(per_page)
            .offset((page - 1) * per_page)
        ).scalars().all()

    return jsonify({
        "items": [run_to_dict(run) for run in runs],
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": pages,
    }), 200


@runs_bp.get("/<int:run_id>")
@token_required
def get_run(run_id):
    if db.session.get(User, g.current_user_id) is None:
        return jsonify({
            "code": "UNAUTHORIZED",
            "message": "Account no longer exists.",
        }), 401

    run, error = get_owned_run_or_error(run_id)
    if error is not None:
        return error

    return jsonify(run_to_dict(run)), 200


@runs_bp.patch("/<int:run_id>")
@token_required
def update_run(run_id):
    if db.session.get(User, g.current_user_id) is None:
        return jsonify({"code": "UNAUTHORIZED", "message": "Account no longer exists."}), 401

    run, error = get_owned_run_or_error(run_id)
    if error is not None:
        return error

    data = request.get_json(silent=True)
    validated, errors = validate_run_payload(data, partial=True)
    if errors:
        return validation_error(errors)

    for field, value in validated.items():
        setattr(run, field, value)
    db.session.commit()
    return jsonify(run_to_dict(run)), 200


@runs_bp.delete("/<int:run_id>")
@token_required
def delete_run(run_id):
    if db.session.get(User, g.current_user_id) is None:
        return jsonify({"code": "UNAUTHORIZED", "message": "Account no longer exists."}), 401

    run, error = get_owned_run_or_error(run_id)
    if error is not None:
        return error

    db.session.delete(run)
    db.session.commit()
    return "", 204
