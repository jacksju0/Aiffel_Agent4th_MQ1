"""사주 결과에 맞는 풀이 문구를 고른다. 규칙은 PRD 6장 F5와 기술명세서 4.3을 따른다."""

import json
from dataclasses import dataclass
from pathlib import Path

from back.saju.calculator import SajuResult

TEXTS = json.loads(Path(__file__).with_name("texts.json").read_text(encoding="utf-8"))

MANY_FROM = 3  # 이 개수부터 "많음"이다. 0개는 "부족"이다


@dataclass(frozen=True)
class Interpretation:
    day_master: dict[str, str]  # 키는 성격, 재물, 직업, 애정
    elements: list[str]  # 많거나 부족한 오행의 문구. 없으면 균형 문구 하나


def interpret(result: SajuResult) -> Interpretation:
    """일간과 오행 개수에 맞는 문구를 돌려준다."""
    return Interpretation(
        day_master=dict(TEXTS["day_master"][result.day[0]]),
        elements=_element_texts(result.elements),
    )


def _element_texts(counts: dict[str, int]) -> list[str]:
    texts = []
    for name, by_level in TEXTS["elements"].items():
        if counts[name] >= MANY_FROM:
            texts.append(by_level["많음"])
        elif counts[name] == 0:
            texts.append(by_level["부족"])
    return texts or [TEXTS["balance"]]
