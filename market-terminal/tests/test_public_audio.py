from datetime import date

from app.public_audio import script_from_public
from app.audio_brief import speakable

SAMPLE = {
    "standfirst": "Bitcoin opens at $46,734, just as the Act lapses.",
    "html": ('<h2>What matters today</h2><ul><li><strong>Bitcoin slides</strong> Bitcoin is $46,734 (-5.3%). '
             '(<a href="x">The Defiant</a>)</li></ul><h2>News</h2><ol><li><strong><a href="y">Big headline</a></strong>'
             ' — The Block · <a href="z">Crypto</a>.<br />\n   A summary line.</li></ol><h2>From podcasts</h2><ul><li>skip</li></ul>'),
}


def test_public_script_reads_only_public_parts():
    text = script_from_public(SAMPLE, date(2027, 1, 2))
    assert text.startswith("This is Jacob Joseph's Daily Briefing for Saturday 2 January 2027.")
    assert "46,734 dollars, just" in text
    assert "(down 5.3 per cent)" in text
    assert "The Defiant" not in text  # trailing source lists are not read
    assert "Big headline, from The Block. A summary line." in text
    assert "skip" not in text
    assert text.endswith("This briefing is not investment advice.")


def test_speakable_keeps_spacing():
    assert speakable("at $1.2bn today") == "at 1.2 billion dollars today"
    assert speakable("$46,734, then") == "46,734 dollars, then"
