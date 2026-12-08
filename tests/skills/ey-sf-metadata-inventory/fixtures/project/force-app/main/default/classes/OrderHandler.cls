public with sharing class OrderHandler {
    public void handle(List<SObject> rows) { OrderService.run(); }
}
