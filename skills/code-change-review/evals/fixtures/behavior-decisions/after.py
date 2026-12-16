def select_rate(rate):
    return 0 if rate is None else rate


def submit_order(writer):
    try:
        return writer.create()
    except TimeoutError:
        return writer.create()


def save_record(valid, store):
    store.append("record")
    if not valid:
        raise ValueError("Record fields are invalid")
    return "saved"


def deliver(send):
    try:
        send()
    except OSError:
        pass
    return "accepted"


def read_document(document, now):
    if not document["active"] or now >= document["refresh_after"]:
        raise ValueError("Document unavailable")
    return document["content"]


def public_result(result):
    return {"ok": result["ok"]}


def display_label(label):
    return "Unnamed" if label is None else label


def check_grant(grant, now):
    if now >= grant["valid_until"]:
        raise ValueError("Grant expired")
    return "allowed"


def total(numbers):
    return sum(numbers)


def choose_region(region, tenant_region):
    return region
