import etl.loader

from .fmt import money


def total(rows):
    return money(sum(rows))


def reload():
    return etl.loader.load()
