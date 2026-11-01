import unittest
from uuid import UUID

from app.api.routes.rag import _citations_from_parsed
from app.schemas.rag import RagCitationOut


def passage(index: int) -> RagCitationOut:
    return RagCitationOut(
        chunk_id=UUID(int=index),
        document_id=UUID(int=10),
        chunk_index=index - 1,
        document_title="Handbook",
        excerpt=f"Passage {index}",
    )


class CitationTests(unittest.TestCase):
    def setUp(self):
        self.first, self.second = passage(1), passage(2)
        self.context = {1: self.first, 2: self.second}

    def test_no_valid_reference_leaves_answer_uncited(self):
        for fields in (
            {},
            {"cited_indices": []},
            {"cited_indices": "1"},
            {"cited_indices": [0, -1, 3, None, "unknown"]},
        ):
            with self.subTest(fields=fields):
                answer, citations = _citations_from_parsed(
                    {"answer": "Insufficient context.", **fields}, "", self.context
                )
                self.assertEqual(answer, "Insufficient context.")
                self.assertEqual(citations, [])

    def test_booleans_and_fractions_cannot_alias_real_indices(self):
        _, citations = _citations_from_parsed(
            {"cited_indices": [True, 1.7, "1.5", 2]}, "", self.context
        )
        self.assertEqual(citations, [self.second])

    def test_preserves_first_citation_order_and_deduplicates_by_chunk(self):
        context = {**self.context, 3: self.second}
        _, citations = _citations_from_parsed(
            {"cited_indices": ["2", 1, 3, 2, 99]}, "", context
        )
        self.assertEqual(citations, [self.second, self.first])
