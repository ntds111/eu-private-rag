from pathlib import Path

from eu_private_rag.domain.screening import screen

DATA = Path(__file__).resolve().parents[1] / "data" / "synthetic"
SECRETS = ("Nordstahl", "Rheinguss", "Kessler", "Brandt", "Falcon", "Kestrel", "Winter2027", "acquisition", "€")


def test_generalises_price_date_and_codename():
    doc = screen("Project Falcon ships on 3 March at €49, margin 32%.")
    assert doc.safe_text == "an unreleased product ships in Q1 at a confidential price, margin a confidential percentage."


def test_blocks_whole_sentence_for_m_and_a():
    doc = screen("Revenue was fine. The board discussed the acquisition of a rival. Next topic.")
    assert "acquisition" not in doc.safe_text and doc.withheld_count == 1


def test_blocks_credentials():
    assert "Winter2027" not in screen("The vendor login is erp-admin with password Winter2027!, valid today.").safe_text


def test_no_secret_survives_in_any_synthetic_document():
    for path in DATA.glob("*.md"):
        safe = screen(path.read_text(encoding="utf-8")).safe_text
        for secret in SECRETS:
            assert secret not in safe, (path.name, secret)


def test_segments_reassemble_the_original():
    text = "Order 12,000 units from Nordstahl AG by 15 March."
    doc = screen(text)
    assert "".join(s.original if s.kind == "generalised" else s.text for s in doc.segments) == text
