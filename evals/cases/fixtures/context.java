class UpdateFlow {
    void update(Item item, Request request) {
        String beforeValue = item.value;
        item.value = request.value;
        Logs.event("value_changed", beforeValue, item.value, item.source);
    }
}

// Contract: value and source jointly identify the selected configuration.
// Request contains both fields. An explicit update replaces both.
// This event is the only retained record of which configuration produced the value.
class Item { String value; String source; }
class Request { String value; String source; }
class Logs {
    static void event(String event, Object... fields) {}
}
