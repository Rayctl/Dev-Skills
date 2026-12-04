def collect(items):
    return list(items)


def public_response(items):
    result = collect(items)
    return {"items": [] if result is None else result}
