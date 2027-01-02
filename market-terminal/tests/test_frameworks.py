from app import frameworks


def test_clean_checks_shape_and_numbers():
    talk = {"framework": "SCQA", "parts": ["Stablecoins hold $300bn.", "Banks worry.", "Will deposits move?", "Slowly."]}
    assert frameworks.clean(talk, ["Supply reached $300bn in December."])[0]["framework"] == "SCQA"
    assert frameworks.clean(talk, ["No figures here."])[0] is None
    assert frameworks.clean({"framework": "PSB", "parts": ["a", "b"]}, [""])[0] is None
    assert frameworks.clean({"framework": "XYZ", "parts": ["a", "b", "c"]}, [""])[0] is None
    assert frameworks.clean(None, [""]) == (None, None)


def test_labels_and_markdown():
    talk = {"framework": "PREP", "parts": ["P", "R", "E", "P2"]}
    assert frameworks.labelled(talk) == [("Point", "P"), ("Reason", "R"), ("Example", "E"), ("Point", "P2")]
    lines = frameworks.markdown(talk)
    assert lines[0].strip() == "*PREP*" and lines[-1] == "    - **Point:** P2"
    assert frameworks.markdown(None) == []


def test_every_summary_schema_asks_for_talk():
    from app import knowledge_base, newsletters, podcasts, reports
    for schema in (podcasts.SUMMARY_SCHEMA, newsletters.SCHEMA, reports.SCHEMA, knowledge_base.SCHEMA):
        assert "talk" in schema["required"] and schema["properties"]["talk"] is frameworks.TALK_SCHEMA or \
            schema["properties"]["talk"] == frameworks.TALK_SCHEMA
    assert "speaking framework" in podcasts.SYSTEM and "speaking framework" in knowledge_base.SYSTEM


def test_pyramid():
    talk = {"framework": "PYRAMID", "parts": ["Main.", "One.", "Two.", "Three."]}
    assert frameworks.clean(talk, [""])[0]["framework"] == "PYRAMID"
    assert frameworks.labelled(talk)[0] == ("Main point", "Main.")
    assert "PYRAMID" in frameworks.TALK_SCHEMA["properties"]["framework"]["enum"]
