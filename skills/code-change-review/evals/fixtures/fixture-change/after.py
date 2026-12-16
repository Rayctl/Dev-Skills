def run(request):
    if not request.get("tag"):
        return {}
    return {"value": request["value"], "tag": request["tag"]}
