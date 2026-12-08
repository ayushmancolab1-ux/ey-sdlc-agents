from .calc import add


def total(xs):
    return sum(add(x, 0) for x in xs)
