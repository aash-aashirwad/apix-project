from app.cpi_client import parse_transport_row, compare_apix_to_cpi_transport
from tests.fixtures_real_cpi_text import REAL_CPI_JULY_2026_ANNEXURE_I_EXCERPT


def test_parse_transport_row_against_real_government_text():
    """
    This is the test that actually matters: the fixture is real text
    fetched directly from MoSPI's published July 2026 CPI press release,
    not an invented sample. If this passes, the regex genuinely handles
    the government's real document formatting.
    """
    result = parse_transport_row(REAL_CPI_JULY_2026_ANNEXURE_I_EXCERPT)
    assert result is not None
    assert result["transport_index_combined"] == 105.63
    assert result["transport_inflation_yoy_combined"] == 4.43
    assert result["transport_index_rural"] == 105.73
    assert result["transport_index_urban"] == 105.51


def test_parse_transport_row_returns_none_on_unrelated_text():
    result = parse_transport_row("This document has nothing to do with CPI at all.")
    assert result is None


def test_parse_transport_row_does_not_confuse_with_other_divisions():
    # Ensure it doesn't accidentally match the Health (06) or Communication (08) rows
    result = parse_transport_row(REAL_CPI_JULY_2026_ANNEXURE_I_EXCERPT)
    assert result["transport_index_combined"] != 104.75  # that's Health's combined index
    assert result["transport_index_combined"] != 104.26  # that's Info & Comm's combined index


def test_compare_apix_to_cpi_transport_with_live_data():
    cpi_data = {
        "transport_index_combined": 105.63,
        "transport_inflation_yoy_combined": 4.43,
        "as_of": "2026-07",
        "live": True,
        "source_url": "https://www.mospi.gov.in/example.pdf",
    }
    result = compare_apix_to_cpi_transport(apix_value=110.5, apix_base=100.0, cpi_data=cpi_data)
    assert result["apix_pct_change_from_base"] == 10.5
    assert result["cpi_transport_index"] == 105.63
    assert result["cpi_is_live"] is True


def test_compare_apix_to_cpi_transport_with_fallback_data():
    cpi_data = {
        "transport_index_combined": 105.63,
        "live": False,
        "reason": "test fallback reason",
    }
    result = compare_apix_to_cpi_transport(apix_value=105.0, apix_base=100.0, cpi_data=cpi_data)
    assert result["cpi_is_live"] is False
    assert result["cpi_data_note"] == "test fallback reason"
