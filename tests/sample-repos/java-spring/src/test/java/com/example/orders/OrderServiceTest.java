package com.example.orders;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.math.BigDecimal;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;

class OrderServiceTest {

    @Test
    @Tag("STORY-1")
    void approvesWithinLimit() {
        OrderService service = new OrderService();
        Order order = new Order("o1", "c1", new BigDecimal("100"), "NEW");
        assertEquals("APPROVE", service.decide(order, new BigDecimal("500"), BigDecimal.ZERO, false, false));
    }
}
