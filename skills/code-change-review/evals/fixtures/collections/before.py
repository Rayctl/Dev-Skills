def collect(items):
    if not items:
        return None
    return items[0] if len(items) == 1 else items


def public_response(items):
    result = collect(items)
    return {"items": [] if result is None else result}
