def save(rule, catalog):
    return dict(rule)


def execute(rule, catalog, row):
    if not rule.get("enabled", True):
        return {}
    return {rule["field"]: row.get(rule["source"])}
