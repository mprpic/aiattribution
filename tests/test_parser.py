import json
from pathlib import Path

import pytest

from aiattribution.parser import ParserError, parse_statement


@pytest.fixture
def fixtures():
    fixtures_path = Path(__file__).parent / "fixtures.json"
    with open(fixtures_path) as f:
        return json.load(f)


def test_valid_statements(fixtures):
    for item in fixtures["valid_statements"]:
        statement = item["statement"]
        description = item["description"]

        # Should not raise any exception
        attribution = parse_statement(statement)

        # Verify round-trip: parse -> to_statement should match original
        regenerated = attribution.to_statement()
        assert regenerated == statement, f"Failed round-trip for: {description}"

        # Verify explanation can be generated
        explanation = attribution.to_explanation()
        assert explanation, f"Empty explanation for: {description}"


def test_all_invalid_statements(fixtures):
    """Test that all invalid statements fail with expected errors."""
    for item in fixtures["invalid_statements"]:
        statement = item["statement"]
        expected_error = item["error"]
        description = item["description"]

        # Should raise ParserError
        with pytest.raises(ParserError) as exc_info:
            parse_statement(statement)

        # Verify error message matches expected
        assert expected_error in str(exc_info.value), (
            f"Unexpected error for {description}."
            f"Expected '{expected_error}', got '{exc_info.value}'"
        )


class TestStatementComponents:
    def test_version_parsing(self):
        """Test that version 1.0 is correctly parsed and other versions are rejected."""
        attribution = parse_statement("AIA EAI Hin R v1.0")
        assert attribution.version == "1.0"

        # Unsupported versions should raise ParserError
        with pytest.raises(ParserError, match="Unsupported statement version"):
            parse_statement("AIA EAI Hin R v2.5")

    def test_model_parsing(self):
        """Test that model names are correctly parsed."""
        attribution = parse_statement("AIA PAI Ce Hin R GPT-4 v1.0")
        assert attribution.model == "GPT-4"

        attribution = parse_statement("AIA PAI Ce Hin R Gemini 2.5 Pro v1.0")
        assert attribution.model == "Gemini 2.5 Pro"

        attribution = parse_statement("AIA PAI Ce Hin R v1.0")
        assert attribution.model is None

    def test_multiple_contributions_parsing(self):
        """Test that multiple contributions are correctly parsed."""
        attribution = parse_statement("AIA PAI Se Ce Nc Hin R v1.0")
        assert len(attribution.contributions) == 3

        contribs = [c.abbr for c in attribution.contributions]
        assert "Se" in contribs
        assert "Ce" in contribs
        assert "Nc" in contribs

    def test_multiple_initiatives_parsing(self):
        """Test that multiple initiatives are correctly parsed."""
        attribution = parse_statement("AIA PAI Ce Hin Ain R v1.0")
        assert len(attribution.initiative) == 2

        initiative_abbrs = [i.abbr for i in attribution.initiative]
        assert "Hin" in initiative_abbrs
        assert "Ain" in initiative_abbrs
