"""Speaking frameworks for the private terminal: every summary also comes as a short spoken answer
in a structure that is easy to remember and say out loud when someone asks about the topic.

    PREP   Point, Reason, Example, Point     an opinion or thesis you can defend
    WSN    What, So what, Now what           news, data moves, events
    SCQA   Situation, Complication, Question, Answer   a report, an analysis, a long argument
    PSB    Problem, Solution, Benefit        a company, product, protocol or policy
    PYRAMID  Main point, then three supports  a conclusion drawn from several strands of evidence

The model picks the framework that fits the item and fills each part in one or two spoken
sentences. Stored as {"framework": "SCQA", "parts": [...]} on the private record only: nothing
here reaches the public website. Numbers in it must appear in the source, like everything else.
"""
from typing import Optional

FRAMEWORKS = {
    "PREP": {"name": "PREP", "labels": ["Point", "Reason", "Example", "Point"],
             "use": "an opinion or thesis to defend"},
    "WSN": {"name": "What, So what, Now what", "labels": ["What", "So what", "Now what"],
            "use": "news, data moves and events"},
    "SCQA": {"name": "SCQA", "labels": ["Situation", "Complication", "Question", "Answer"],
             "use": "a report, analysis or long argument"},
    "PSB": {"name": "Problem, Solution, Benefit", "labels": ["Problem", "Solution", "Benefit"],
            "use": "a company, product, protocol or policy"},
    "PYRAMID": {"name": "Pyramid Principle", "labels": ["Main point", "Support 1", "Support 2", "Support 3"],
                "use": "a conclusion drawn from several strands of evidence"},
}

TALK_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["framework", "parts"],
    "description": "The item as a short spoken answer in one speaking framework, for the analyst to say aloud.",
    "properties": {
        "framework": {"type": "string", "enum": list(FRAMEWORKS)},
        "parts": {"type": "array", "minItems": 3, "maxItems": 4,
                  "items": {"type": "string", "description": "One or two spoken sentences for this part, in order."}},
    },
}

GUIDE = """
Also return "talk": the item as a short answer the analyst could say out loud if asked about it,
in one speaking framework. Pick the one that fits:
- PREP (Point, Reason, Example, Point): an opinion or thesis to defend.
- WSN (What, So what, Now what): news, data moves, events.
- SCQA (Situation, Complication, Question, Answer): a report, analysis or long argument.
- PSB (Problem, Solution, Benefit): a company, product, protocol or policy.
- PYRAMID (Pyramid Principle: the main point first, then three separate supports that do not overlap):
  a conclusion drawn from several strands of evidence.
Give exactly one part per label, in order (PREP, SCQA and PYRAMID have four, WSN and PSB three). Each part is
one or two plain spoken sentences, no bullet points. Use only facts and figures from the source;
"Now what" is what to watch or ask next, framed as a question or hypothesis, never advice."""


def clean(talk: Optional[dict], sources: list) -> tuple:
    """(talk or None, reason it was dropped or None). Drops a wrong shape or a number the sources lack."""
    from app.briefing import unsupported_numbers
    if not isinstance(talk, dict):
        return None, None
    framework = FRAMEWORKS.get(talk.get("framework"))
    parts = [str(p).strip() for p in talk.get("parts") or [] if str(p).strip()]
    if not framework or len(parts) != len(framework["labels"]):
        return None, f"talk: {talk.get('framework')} with {len(parts)} parts"
    missing = unsupported_numbers(" ".join(parts), sources)
    if missing:
        return None, f"talk: stated {', '.join(sorted(missing))}, not in the source"
    return {"framework": talk["framework"], "parts": parts}, None


def labelled(talk: Optional[dict]) -> list:
    """[(label, text)] in order, or [] when there is none."""
    if not talk or talk.get("framework") not in FRAMEWORKS:
        return []
    return list(zip(FRAMEWORKS[talk["framework"]]["labels"], talk.get("parts") or []))


def markdown(talk: Optional[dict], escape=lambda s: s) -> list:
    """Markdown lines: the framework's name, then each part with its label in bold."""
    pairs = labelled(talk)
    if not pairs:
        return []
    # Four spaces: Python-Markdown nests a list under a bullet only at four.
    return [f"    *{FRAMEWORKS[talk['framework']]['name']}*", ""] + [f"    - **{label}:** {escape(text)}" for label, text in pairs]
