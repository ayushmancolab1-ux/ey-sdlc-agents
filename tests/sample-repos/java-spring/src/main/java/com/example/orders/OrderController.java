package com.example.orders;

import java.math.BigDecimal;

// STORY-2: expose order decisions over HTTP
public class OrderController {

    private final OrderService service = new OrderService();

    public String decide(String id, String customerId, String amount) {
        Order order = new Order(id, customerId, new BigDecimal(amount), "NEW");
        return service.decide(order, new BigDecimal("5000"), service.totalForCustomer(customerId), false, false);
    }
}
