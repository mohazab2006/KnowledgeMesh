import unittest
from unittest.mock import patch
from uuid import UUID

from app.core import mmr
from app.schemas.search import RetrievedChunkOut


def candidates(*vectors: list[float]):
    return [
        (
            RetrievedChunkOut(
                chunk_id=UUID(int=i + 1),
                document_id=UUID(int=1),
                chunk_index=i,
                document_title="Guide",
                content=f"Passage {i}",
                distance=0.0,
            ),
            vector,
        )
        for i, vector in enumerate(vectors)
    ]


class MmrTests(unittest.TestCase):
    def test_balances_relevance_against_all_previous_selections(self):
        rows = candidates([1, 0], [1, 0], [0, 1], [0, 1], [-1, 0])
        before = rows.copy()
        result = mmr.mmr_select([1, 0], rows, top_k=3, lambda_mult=0.25)
        self.assertEqual([c.chunk_index for c in result], [0, 4, 2])
        self.assertEqual(rows, before)

    def test_negative_similarities_are_not_clamped_to_zero(self):
        rows = candidates([1, 0], [0, 1], [-1, 0])
        result = mmr.mmr_select([1, 0], rows, top_k=2, lambda_mult=0)
        self.assertEqual([c.chunk_index for c in result], [0, 2])

    def test_stable_ties_and_selection_limits(self):
        rows = candidates([0, 0], [1, 0], [1, 0])
        result = mmr.mmr_select([1, 0], rows, top_k=5, lambda_mult=1)
        self.assertEqual([c.chunk_index for c in result], [1, 2, 0])
        self.assertEqual(mmr.mmr_select([1, 0], rows, 0, 0.5), [])
        self.assertEqual(mmr.mmr_select([1, 0], [], 1, 0.5), [])

    def test_only_compares_remaining_candidates_to_each_new_selection(self):
        rows = candidates([1, 0], [0, 1], [-1, 0], [0, -1])
        with patch.object(mmr, "cosine_sim", wraps=mmr.cosine_sim) as cosine:
            mmr.mmr_select([1, 1], rows, top_k=3, lambda_mult=0.55)
        # Four query comparisons, then three and two redundancy comparisons.
        self.assertLessEqual(cosine.call_count, 4 + 3 + 2)
