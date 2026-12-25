def validate_run_payload(data, *, partial=False):
    if not isinstance(data, dict):
        return None, {"body": ["A JSON object is required."]}

    allowed = {"task", "prompt", "configuration", "outcome", "failures"}
    errors = {}
    unknown = sorted(set(data) - allowed)
    if unknown:
        errors["body"] = [f"Unknown fields: {', '.join(unknown)}."]
    elif partial and not (set(data) & allowed):
        errors["body"] = ["At least one update field is required."]

    for field in ("task", "prompt"):
        if not partial or field in data:
            value = data.get(field)
            if not isinstance(value, str) or not value.strip():
                errors[field] = ["A non-empty string is required."]

    if "configuration" in data:
        value = data["configuration"]
        if value is not None and not isinstance(value, dict):
            errors["configuration"] = ["Must be a JSON object or null."]

    for field in ("outcome", "failures"):
        if field in data and data[field] is not None and not isinstance(data[field], str):
            errors[field] = ["Must be a string or null."]

    if errors:
        return None, errors

    validated = {field: data[field] for field in allowed if field in data}
    if not partial:
        for field in ("configuration", "outcome", "failures"):
            validated.setdefault(field, None)
    return validated, {}
