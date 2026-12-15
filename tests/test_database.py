"""Tests for the SQLite data layer (database.py).

Each test runs against a throw-away database file via monkeypatching
database.DB_PATH, so the real data/interview_prep.db is never touched.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import database
import pytest


@pytest.fixture()
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "test.db"))
    database.init_db()
    return database


def test_candidate_round_trip(db):
    cid = db.create_candidate("Test User", "ML Engineer", "resume text",
                              ["python", "pytorch"], "exp", "projects")
    row = db.get_candidate(cid)
    assert row["name"] == "Test User"
    assert row["target_role"] == "ML Engineer"
    assert json.loads(row["skills"]) == ["python", "pytorch"]
    assert db.get_latest_candidate()["id"] == cid


def test_session_and_questions(db):
    cid = db.create_candidate("A", "AI Engineer", "", [], "", "")
    sid = db.create_session(cid, "technical")
    db.add_questions(sid, [
        {"category": "ml", "question_text": "What is overfitting?"},
        {"category": "dsa", "question_text": "Explain a hash map."},
    ])
    session = db.get_session(sid)
    assert session["candidate_id"] == cid
    assert session["status"] == "in_progress"


def test_answer_and_completion_flow(db):
    cid = db.create_candidate("B", "ML Engineer", "", [], "", "")
    sid = db.create_session(cid, "behavioral")
    db.add_questions(sid, [{"category": "general", "question_text": "Tell me about yourself."}])
    questions = db.get_questions_for_session(sid)
    assert len(questions) == 1
    db.save_answer(questions[0]["id"], "I build ML systems.", 8.0,
                   "clear", "add metrics", "structure + impact")
    answers = db.get_answers_for_session(sid)
    assert len(answers) == 1
    assert answers[0]["score"] == 8.0
    db.complete_session(sid, 8.0, "Strong session")
    completed = db.get_completed_sessions_with_scores(cid)
    assert len(completed) == 1
    assert completed[0]["overall_score"] == 8.0
