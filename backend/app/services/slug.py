import re
from sqlalchemy.orm import Session


def slugify(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9\s-]", "", s)
    s = re.sub(r"[\s_-]+", "-", s)
    s = s.strip("-")
    return s[:72] or "pharmacy"


def make_unique_slug(db: Session, model, base_text: str, column_name: str = "slug") -> str:
    base = slugify(base_text)
    candidate = base
    counter = 2
    col = getattr(model, column_name)
    while db.query(model).filter(col == candidate).first() is not None:
        candidate = f"{base}-{counter}"
        counter += 1
    return candidate
