"""TDD tests for evaluate_bet_confidence() — D12 win-rate-optimized strategy.

D12 three-level confidence (live 116R verified):
  "A" (勝負): ◎score >= 67 AND ◎odds <= 3.0倍 → BUY ◎単勝 (50% WR)
  "B" (推奨): ◎score >= 64 AND ◎odds <= 2.5倍 → 推奨 (40% WR)
  "C" (SKIP): 条件不一致 → 見送り
"""
from __future__ import annotations

import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.predictor.bet_optimizer import evaluate_bet_confidence, SHOUBU_MIN_SCORE


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_predictions(scores: list) -> list:
    return [{"horseNumber": i + 1, "score": s} for i, s in enumerate(scores)]


def _make_entries(odds_by_horse: dict) -> list:
    return [{"horseNumber": hn, "odds": odds} for hn, odds in odds_by_horse.items()]


def _make_race_info(head_count: int) -> dict:
    return {"headCount": head_count}


# ---------------------------------------------------------------------------
# 1. A Rank (勝負) — ◎score >= 67 AND odds <= 3.0倍
# ---------------------------------------------------------------------------

class TestARank:
    """A = 勝負: ◎score >= 67 AND ◎odds in (0, 3.0]."""

    def test_high_score_and_good_odds_returns_a(self):
        predictions = _make_predictions([90, 60, 40])
        entries = _make_entries({1: 2.5, 2: 8.0, 3: 15.0})
        result = evaluate_bet_confidence(predictions, _make_race_info(16), entries)
        assert result == "A"

    def test_score_at_threshold_and_odds_in_range(self):
        """◎score=67.0, odds=2.5 → 'A'."""
        predictions = _make_predictions([67.0, 50, 40])
        entries = _make_entries({1: 2.5, 2: 8.0, 3: 15.0})
        result = evaluate_bet_confidence(predictions, _make_race_info(12), entries)
        assert result == "A"

    def test_odds_exactly_3(self):
        """◎odds=3.0 (upper bound, inclusive) → 'A'."""
        predictions = _make_predictions([70, 50, 30])
        entries = _make_entries({1: 3.0, 2: 8.0, 3: 15.0})
        result = evaluate_bet_confidence(predictions, _make_race_info(16), entries)
        assert result == "A"

    def test_low_odds_still_a(self):
        """◎odds=1.2 (低オッズも対象) → 'A'."""
        predictions = _make_predictions([71, 50, 30])
        entries = _make_entries({1: 1.2, 2: 8.0, 3: 15.0})
        result = evaluate_bet_confidence(predictions, _make_race_info(16), entries)
        assert result == "A"

    def test_odds_above_3_not_a(self):
        """◎score=70, odds=3.5 → NOT 'A' (exceeds 3.0 ceiling)."""
        predictions = _make_predictions([70, 50, 30])
        entries = _make_entries({1: 3.5, 2: 8.0, 3: 15.0})
        result = evaluate_bet_confidence(predictions, _make_race_info(16), entries)
        assert result != "A"

    def test_score_below_67_not_a(self):
        """◎score=66.9, odds=2.5 → NOT 'A'."""
        predictions = _make_predictions([66.9, 50, 30])
        entries = _make_entries({1: 2.5, 2: 8.0, 3: 15.0})
        result = evaluate_bet_confidence(predictions, _make_race_info(16), entries)
        assert result != "A"


# ---------------------------------------------------------------------------
# 2. B Rank (推奨) — ◎score >= 64 AND odds <= 2.5倍
# ---------------------------------------------------------------------------

class TestBRank:
    """B = 推奨: ◎score >= 64 AND ◎odds in (0, 2.5]."""

    def test_score_64_odds_2_returns_b(self):
        """◎score=64, odds=2.0 → 'B' (below A score threshold)."""
        predictions = _make_predictions([64, 50, 40])
        entries = _make_entries({1: 2.0, 2: 10.0, 3: 15.0})
        result = evaluate_bet_confidence(predictions, _make_race_info(16), entries)
        assert result == "B"

    def test_score_66_odds_2_5_returns_b(self):
        """◎score=66, odds=2.5 → 'B' (score<67, within B odds)."""
        predictions = _make_predictions([66, 50, 40])
        entries = _make_entries({1: 2.5, 2: 10.0, 3: 15.0})
        result = evaluate_bet_confidence(predictions, _make_race_info(16), entries)
        assert result == "B"

    def test_a_takes_priority_over_b(self):
        """◎score=67, odds=2.5 → 'A' (A checked first)."""
        predictions = _make_predictions([67, 50, 40])
        entries = _make_entries({1: 2.5, 2: 10.0, 3: 15.0})
        result = evaluate_bet_confidence(predictions, _make_race_info(16), entries)
        assert result == "A"

    def test_odds_above_2_5_not_b(self):
        """◎score=65, odds=3.0 → 'C' (exceeds B ceiling 2.5)."""
        predictions = _make_predictions([65, 50, 30])
        entries = _make_entries({1: 3.0, 2: 8.0, 3: 15.0})
        result = evaluate_bet_confidence(predictions, _make_race_info(16), entries)
        assert result == "C"

    def test_score_below_64_not_b(self):
        """◎score=63.9 → 'C'."""
        predictions = _make_predictions([63.9, 50, 30])
        entries = _make_entries({1: 2.0, 2: 8.0, 3: 15.0})
        result = evaluate_bet_confidence(predictions, _make_race_info(16), entries)
        assert result == "C"


# ---------------------------------------------------------------------------
# 3. C Rank (SKIP)
# ---------------------------------------------------------------------------

class TestCRank:
    """C = SKIP: Neither A nor B conditions met."""

    def test_high_odds_returns_c(self):
        """◎score=70, odds=5.0 → 'C' (too high for both A and B)."""
        predictions = _make_predictions([70, 50, 30])
        entries = _make_entries({1: 5.0, 2: 8.0, 3: 15.0})
        result = evaluate_bet_confidence(predictions, _make_race_info(16), entries)
        assert result == "C"

    def test_low_score_returns_c(self):
        """◎score=55 → 'C' (below both thresholds)."""
        predictions = _make_predictions([55, 50, 30])
        entries = _make_entries({1: 2.0, 2: 8.0, 3: 15.0})
        result = evaluate_bet_confidence(predictions, _make_race_info(16), entries)
        assert result == "C"

    def test_no_entries_returns_c(self):
        """No entries → 'C'."""
        predictions = _make_predictions([75, 50, 30])
        result = evaluate_bet_confidence(predictions, _make_race_info(16), None)
        assert result == "C"

    def test_no_predictions_returns_c(self):
        result = evaluate_bet_confidence([], _make_race_info(16), [])
        assert result == "C"

    def test_mid_odds_mid_score_returns_c(self):
        """◎score=65, odds=4.0 → 'C' (odds too high for B, score too low for A)."""
        predictions = _make_predictions([65, 50, 30])
        entries = _make_entries({1: 4.0, 2: 8.0, 3: 15.0})
        result = evaluate_bet_confidence(predictions, _make_race_info(16), entries)
        assert result == "C"


# ---------------------------------------------------------------------------
# 4. Constants check
# ---------------------------------------------------------------------------

class TestConstants:

    def test_shoubu_min_score_constant_is_67(self):
        assert SHOUBU_MIN_SCORE == 67.0

    def test_buy_honmei_odds_max_is_3(self):
        from backend.predictor.bet_optimizer import BUY_HONMEI_ODDS_MAX
        assert BUY_HONMEI_ODDS_MAX == 3.0

    def test_b_rank_odds_max_is_2_5(self):
        from backend.predictor.bet_optimizer import REC_B1_HONMEI_ODDS_MAX
        assert REC_B1_HONMEI_ODDS_MAX == 2.5
