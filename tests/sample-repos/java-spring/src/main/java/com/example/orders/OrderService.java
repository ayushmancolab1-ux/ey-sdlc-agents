package com.example.orders;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;

// STORY-1: credit-limit guard for order approval
public class OrderService {

    private final List<Order> orders = new ArrayList<>();

    public String decide(Order order, BigDecimal creditLimit, BigDecimal openBalance, boolean vip, boolean blocked) {
        if (order == null) {
            return "INVALID";
        }
        if (blocked) {
            return "REJECT";
        }
        BigDecimal exposure = openBalance.add(order.amount());
        if (exposure.compareTo(creditLimit) > 0) {
            if (vip && exposure.compareTo(creditLimit.multiply(new BigDecimal("1.1"))) <= 0) {
                return "APPROVE_WITH_REVIEW";
            } else if (vip) {
                return "HOLD";
            } else if (order.amount().compareTo(new BigDecimal("1000")) < 0 && !blocked) {
                return "HOLD";
            } else {
                return "REJECT";
            }
        }
        for (Order o : orders) {
            if (o.customerId().equals(order.customerId()) && "HOLD".equals(o.status())) {
                return "HOLD";
            }
        }
        return "APPROVE";
    }

    public BigDecimal totalForCustomer(String customerId) {
        BigDecimal total = BigDecimal.ZERO;
        for (Order o : orders) {
            if (o.customerId().equals(customerId)) {
                total = total.add(o.amount());
            }
        }
        return total;
    }

    public BigDecimal totalOnHold(String customerId) {
        BigDecimal total = BigDecimal.ZERO;
        for (Order o : orders) {
            if (o.customerId().equals(customerId)) {
                total = total.add(o.amount());
            }
        }
        return total;
    }

    public void add(Order order) {
        orders.add(order);
    }
}
