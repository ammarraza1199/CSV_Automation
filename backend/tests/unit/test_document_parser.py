"""
Unit tests for document parsing service.
"""
import pytest

from app.services.document_parser import (
    compute_sha256,
    parse_txt,
    parse_docx,
    parse_xlsx,
    parse_document,
)


def test_compute_sha256():
    data = b"hello world"
    digest = compute_sha256(data)
    assert len(digest) == 64
    assert digest == "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"


def test_parse_txt_basic():
    text = "The system shall authenticate users.\nAll actions shall be logged."
    result = parse_txt(text.encode("utf-8"))
    assert result["page_count"] == 1
    assert "The system shall authenticate users." in result["text"]
    assert len(result["anchors"]) == 2


def test_parse_txt_empty():
    result = parse_txt(b"")
    assert result["text"] == ""
    assert result["anchors"] == []


def test_parse_txt_unicode():
    text = "Système de validation. Sécurité."
    result = parse_txt(text.encode("utf-8"))
    assert "Sécurité" in result["text"]


def test_parse_document_txt_dispatch():
    data = b"REQ-001: The system shall provide audit trails."
    result = parse_document(data, "txt")
    assert result["page_count"] == 1
    assert len(result["anchors"]) >= 1


def test_parse_document_unknown_extension():
    result = parse_document(b"data", "xyz")
    assert result["page_count"] == 0
    assert result["text"] == ""


def test_sha256_different_for_different_data():
    d1 = compute_sha256(b"abc")
    d2 = compute_sha256(b"abd")
    assert d1 != d2


def test_sha256_same_for_same_data():
    data = b"reproducible content"
    assert compute_sha256(data) == compute_sha256(data)
