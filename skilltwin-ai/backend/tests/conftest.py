"""Pytest fixtures. Uses an isolated temporary SQLite database and the
deterministic mock providers so tests never depend on external services."""
from __future__ import annotations

import io
import os
import tempfile

# Configure the environment BEFORE importing the application.
_TMP_DIR = tempfile.mkdtemp(prefix="skilltwin_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(_TMP_DIR, 'test.db').replace(os.sep, '/')}"
os.environ["APP_ENV"] = "test"
os.environ["AI_PROVIDER"] = "mock"
os.environ["JOB_PROVIDER"] = "mock"
os.environ["SECRET_KEY"] = "test-secret-key-not-for-production"
os.environ["ENABLE_SCHEDULER"] = "false"
os.environ["RESUME_STORAGE_DIR"] = os.path.join(_TMP_DIR, "resumes")
os.environ["BOOTSTRAP_ADMIN_EMAIL"] = ""
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()


@pytest.fixture(scope="session")
def client():
    from app.db.bootstrap import bootstrap
    from app.main import app

    bootstrap()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def student(client):
    import uuid

    email = f"student_{uuid.uuid4().hex[:8]}@example.com"
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123", "full_name": "Test Student"},
    )
    assert resp.status_code == 201, resp.text
    return {"email": email, "password": "Password123", "client": client}


def make_docx(text: str) -> bytes:
    from docx import Document

    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def make_pdf(text: str) -> bytes:
    import fitz

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=10)
    data = doc.tobytes()
    doc.close()
    return data


SAMPLE_RESUME = """Asha Verma
asha.verma@example.com | +91 98765 43210

Education
BCA, Bangalore University, 2024

Skills
Python, SQL, Microsoft Excel, Pandas, Data Analysis

Projects
Sales Dashboard: Built an interactive dashboard using Excel and SQL for retail data.
Data Cleaning Project: Used Python and Pandas to clean a messy dataset.

Experience
Data Analyst Intern at Acme Corp: wrote SQL queries and built Excel reports.

Certifications
Google Data Analytics Certificate, 2023
"""
