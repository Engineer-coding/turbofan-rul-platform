import rul


def test_package_has_version() -> None:
    assert isinstance(rul.__version__, str)
    assert rul.__version__ != ""


def test_bilerek_kirik() -> None:
    assert 1 + 1 == 3
