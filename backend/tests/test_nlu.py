"""Tests for the deterministic NLU layer (nlu.py).

Run from the backend/ folder:  pytest
"""
import pytest

import nlu


def state(message, history=None):
    return nlu.extract_state(history or [], message)


# --- Regression tests for substring false positives --------------------------

@pytest.mark.parametrize(
    "message, expected_category",
    [
        ("I'd like to start with a history book", "History"),  # was "Art" ("start")
        ("I want a book for my party", None),                   # was "Art" ("party")
    ],
)
def test_category_matches_whole_words_only(message, expected_category):
    assert state(message)["category"] == expected_category


def test_vibe_any_is_not_triggered_inside_other_words():
    # "company" contains "any"; it must not set the vibe to "any"
    assert state("something for the company retreat")["vibe"] is None


def test_new_search_trigger_is_not_triggered_inside_other_words():
    # "exchange" contains "change"; it must not reset the conversation state
    history = [{"role": "user", "text": "a short fun fantasy book"}]
    result = state("exchange", history)
    assert result == {"category": "Fantasy", "length": "short", "vibe": "fun"}


# --- Normal behaviour ---------------------------------------------------------

@pytest.mark.parametrize(
    "message, expected",
    [
        ("I want a science fiction book", {"category": "Science Fiction", "length": None, "vibe": None}),
        ("a long fun romance", {"category": "Romance", "length": "long", "vibe": "fun"}),
        ("a short cozy mystery", {"category": "Mystery", "length": "short", "vibe": "cozy"}),
        ("fantasy novels please", {"category": "Fantasy", "length": None, "vibe": None}),  # plural
    ],
)
def test_extracts_category_length_and_vibe(message, expected):
    assert state(message) == expected


def test_dismissal_phrases_map_to_any():
    result = state("surprise me")
    assert result["vibe"] == "any"
    assert result["length"] == "any"


def test_explicit_new_search_discards_earlier_answers():
    history = [{"role": "user", "text": "a short fun fantasy book"}]
    result = state("actually a long romance", history)
    assert result["category"] == "Romance"
    assert result["length"] == "long"


def test_earlier_answers_in_the_same_session_are_kept():
    history = [{"role": "user", "text": "I like mystery"}]
    result = state("something short", history)
    assert result["category"] == "Mystery"
    assert result["length"] == "short"


# --- Follow-up questions ------------------------------------------------------

def test_asks_for_missing_details_in_order():
    assert nlu.next_question({}) in nlu.CATEGORY_QUESTIONS
    assert nlu.next_question({"category": "Fantasy"}) in nlu.LENGTH_QUESTIONS
    assert nlu.next_question({"category": "Fantasy", "length": "short"}) in nlu.VIBE_QUESTIONS


# --- Query building -----------------------------------------------------------

def test_build_query_combines_vibe_and_category_phrases():
    query = nlu.build_query("Mystery", "gripping")
    assert "suspenseful" in query   # from the vibe expansion
    assert "detective" in query     # from the category expansion


def test_build_query_handles_missing_parts():
    assert nlu.build_query("", "") == ""
    assert "history" in nlu.build_query("History", "")
