def directory(catalog):
    return {name: spec for name, spec in catalog.items() if spec.get("visible", True)}


def save(rule, catalog):
    if rule.get("enabled", True) and rule["field"] not in directory(catalog):
        raise ValueError("Unknown export field")
    return dict(rule)


def execute(rule, catalog, row):
    if not rule.get("enabled", True) or rule["field"] not in directory(catalog):
        return {}
    if rule.get("mode") == "grouped":
        columns = catalog[rule["field"]]["columns"]
        result = row.get(rule["source"], [])
        if any(set(item) - set(columns) for item in result):
            raise ValueError("Unknown grouped column")
        return {rule["field"]: result}
    return {rule["field"]: row.get(rule["source"])}
