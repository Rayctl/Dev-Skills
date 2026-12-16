class ContentTypes {
    private boolean isJsonContentType(String type) {
        return type != null && (type.equalsIgnoreCase("application/json")
                || type.toLowerCase(java.util.Locale.ROOT).endsWith("+json"));
    }

    private RuntimeException invalidName() {
        return new IllegalArgumentException("Name is required");
    }

    void validate(String name, String type) {
        if (name == null) {
            throw invalidName();
        }
        if (isJsonContentType(type)) {
            System.out.println("JSON");
        }
    }
}
