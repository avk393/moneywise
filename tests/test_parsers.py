from types import SimpleNamespace

from moneywise import parsers


class FakeParser:
    bank = "Example Bank"

    def matches(self, sender, subject):
        return sender == "alerts@bank.example"

    def parse(self, message):
        return None


def test_find_parser():
    fake = FakeParser()
    assert parsers.find_parser([fake], "alerts@bank.example", "Hi") is fake
    assert parsers.find_parser([fake], "other@bank.example", "Hi") is None


def test_new_module_is_discovered(monkeypatch):
    fake = FakeParser()
    modules = {
        "moneywise.parsers.base": SimpleNamespace(),
        "moneywise.parsers.example": SimpleNamespace(PARSER=fake),
    }
    names = [SimpleNamespace(name="base"), SimpleNamespace(name="example")]
    monkeypatch.setattr(parsers.pkgutil, "iter_modules", lambda path: names)
    monkeypatch.setattr(parsers, "import_module", modules.__getitem__)
    assert parsers.load_parsers() == [fake]
