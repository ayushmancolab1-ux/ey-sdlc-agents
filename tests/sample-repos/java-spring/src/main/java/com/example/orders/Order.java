package com.example.orders;

import java.math.BigDecimal;

public record Order(String id, String customerId, BigDecimal amount, String status) {
}
