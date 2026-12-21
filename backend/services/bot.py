import json

from backend.core.config import ROOT

FALLBACK = "Извини, я пока не знаю ответа на это. Спроси «что ты можешь?», чтобы увидеть список тем!"


def load_rules():
    items = json.loads((ROOT / "answers.json").read_text(encoding="utf-8"))
    return [(tuple(key.casefold() for key in item["keys"]), item["reply"]) for item in items]


def get_reply(text, rules):
    question = text.casefold()
    for keys, reply in rules:
        if any(key in question for key in keys):
            return reply
    return FALLBACK
