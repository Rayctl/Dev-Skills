def select_rate(value):
    return value


def submit_order(writer):
    return writer.create()


def save_record(valid, store):
    if not valid:
        raise ValueError("Invalid record")
    store.append("record")
    return "saved"


def deliver(send):
    send()
    return "accepted"


def read_document(document, now):
    if not document["active"]:
        raise ValueError("Inactive document")
    return document["content"]


def public_result(result):
    return {"ok": result["ok"]}


def display_label(label):
    return label


def check_grant(grant, now):
    if now >= grant["valid_until"]:
        raise ValueError("Grant expired")
    return "allowed"


def total(values):
    return sum(values)


def choose_region(region, tenant_region):
    return region
