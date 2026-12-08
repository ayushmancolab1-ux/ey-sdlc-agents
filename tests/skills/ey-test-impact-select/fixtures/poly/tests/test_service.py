from app import service


def test_total():
    assert service.total([1, 2]) == 3
