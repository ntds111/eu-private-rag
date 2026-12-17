"""Company policy for the fictional Acme Maschinenbau GmbH. Lives in data, not in detector code."""

from enum import Enum


class Action(str, Enum):
    ALLOW = "allow"
    GENERALISE = "generalise"
    BLOCK = "block"  # withhold the whole sentence

    @property
    def strictness(self) -> int:
        return {Action.ALLOW: 0, Action.GENERALISE: 1, Action.BLOCK: 2}[self]


CATEGORY_ACTIONS: dict[str, Action] = {
    "pricing": Action.GENERALISE,
    "margin": Action.GENERALISE,
    "roadmap_date": Action.GENERALISE,
    "codename": Action.GENERALISE,
    "key_customer": Action.GENERALISE,
    "supplier": Action.GENERALISE,
    "volume": Action.GENERALISE,
    "personal_email": Action.GENERALISE,
    "m_and_a": Action.BLOCK,
    "security": Action.BLOCK,
}

# Glossary: company-specific terms -> (category, generalised wording).
GLOSSARY: dict[str, tuple[str, str]] = {
    "Project Falcon": ("codename", "an unreleased product"),
    "Falcon": ("codename", "an unreleased product"),
    "Project Kestrel": ("codename", "an unreleased product line"),
    "Kessler Automotive": ("key_customer", "a key automotive customer"),
    "Brandt Logistik": ("key_customer", "a key logistics customer"),
    "Nordstahl AG": ("supplier", "a steel supplier"),
    "Nordstahl": ("supplier", "a steel supplier"),
    "Rheinguss GmbH": ("supplier", "a casting supplier"),
    "Rheinguss": ("supplier", "a casting supplier"),
}

M_AND_A_TERMS = ["acquisition", "acquire", "takeover", "merger", "due diligence", "term sheet", "letter of intent"]
SECURITY_TERMS = ["password", "passwort", "vpn key", "admin login", "api key"]
