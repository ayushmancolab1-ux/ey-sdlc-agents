"""Pricing rules (fixture: one very complex function, one simple one)."""


def price(kind, qty, vip, region, coupon):
    total = 0
    if kind == "a":
        total = 1
    elif kind == "b":
        total = 2
    elif kind == "c":
        total = 3
    for _ in range(qty):
        if vip and region == "eu":
            total += 1
        elif vip or coupon:
            total += 2
    while total > 100:
        total -= 10
    try:
        total = total / qty
    except ZeroDivisionError:
        total = 0
    extra = [x for x in range(qty) if x % 2]
    total += len(extra) if extra else 0
    if region == "us" and coupon and not vip:
        total -= 1
    if region == "apac" or region == "latam":
        total += 3
    if coupon == "half":
        total /= 2
    if total < 0:
        total = 0
    return total


def simple(x):
    return x + 1
