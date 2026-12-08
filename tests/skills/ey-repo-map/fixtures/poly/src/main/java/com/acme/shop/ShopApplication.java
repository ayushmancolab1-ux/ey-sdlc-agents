package com.acme.shop;

import com.acme.shop.orders.OrderService;

@SpringBootApplication
public class ShopApplication {
    public static void main(String[] args) {
        new OrderService();
    }
}
