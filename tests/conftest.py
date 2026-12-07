"""Pytest configuration and fixtures."""

import os
import sys
from pathlib import Path

import pytest

# Add app directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Use a test-specific vector store dir
os.environ.setdefault("CHROMA_PERSIST_DIR", "./data/test_chromadb")


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)


@pytest.fixture
def sample_text() -> str:
    """Sample text for testing."""
    return """
    Retrieval-Augmented Generation (RAG) is a technique that combines
    information retrieval with generative language models.

    The key idea is to retrieve relevant context from a knowledge base
    before generating an answer. This allows models to access domain-specific
    information without being retrained.

    Vector databases store embeddings of text chunks. When a user asks a
    question, the question is embedded and similar chunks are retrieved.
    """


@pytest.fixture
def sample_markdown_file(tmp_path):
    """Create a sample markdown file."""
    md_file = tmp_path / "test_doc.md"
    md_file.write_text(
        "# Test Document\n\nThis is a test document for KnowledgeVault.\n"
    )
    return md_file
