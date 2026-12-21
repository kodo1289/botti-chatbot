from backend.services.bot import FALLBACK, get_reply, load_rules


def test_rule_order():
    rules = load_rules()
    assert "Питере" in get_reply("ПОГОДА В ПИТЕРЕ", rules)
    assert "не могу" in get_reply("Погода", rules)


def test_unknown_question():
    assert get_reply("Который час?", load_rules()) == FALLBACK
