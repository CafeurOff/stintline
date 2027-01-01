"""Full-text search over the FIA documents (ADR 0018)."""

from __future__ import annotations

from typing import Any

from django.contrib.postgres.search import SearchVector, SearchVectorField
from django.db.models import Func

SEARCH_CONFIG = "english"
"""Text search configuration of the stored words and of the queries: they must match."""


class PostgresOnly(Func):
    """The expression on Postgres, NULL on the SQLite of the offline tests."""

    template = "%(expressions)s"
    arity = 1

    def as_sqlite(self, compiler: Any, connection: Any, **extra: Any) -> tuple[str, list[Any]]:
        return "NULL", []


def document_words() -> PostgresOnly:
    """Words of a document, the title weighing more than the text."""
    title = SearchVector("title", weight="A", config=SEARCH_CONFIG)
    text = SearchVector("text", weight="B", config=SEARCH_CONFIG)
    return PostgresOnly(title + text, output_field=SearchVectorField())
