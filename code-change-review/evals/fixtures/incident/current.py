def run(item):
    if item.get("state") != "ready":
        raise ValueError("Unsupported item")
    return {"id": item["id"]}
