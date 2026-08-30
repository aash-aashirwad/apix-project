"""
eSankhyiki / MoSPI CPI Client — No API Key Required
--------------------------------------------------------
Rebuilt after discovering (by actually fetching it) that api.mospi.gov.in
requires a provisioned API key that's a genuine external institutional
request — not something resolvable by writing more code. Checking that
assumption instead of accepting it, mospi.gov.in also publishes its CPI
press releases as public PDFs, no auth needed, at
mospi.gov.in/uploads/latestReleases/ — confirmed by directly fetching the
real July 2026 release while building this. This client uses that path
instead, which genuinely removes the "needs a key I can't get" blocker.

Two real steps, both implemented as working code:
  1. discover_latest_cpi_release_url() — fetches MoSPI's releases listing
     page and finds the most recent "Press_Release_CPI" PDF link.
  2. fetch_and_parse_transport_index() — downloads that PDF, extracts
     text (pdfplumber), and regex-parses the Transport division's row
     from Annexure-I (division code 07) for the Combined index and
     inflation figures.

The parser is unit-tested against real fetched government text (see
tests/fixtures_real_cpi_text.py, tests/test_cpi_client.py) — not an
invented sample — so the regex logic is genuinely verified, even though
the network fetch itself can only be exercised from an environment with
open internet access (this dev sandbox is domain-restricted; Render's
free tier is not).

Honesty on what's still true: this sandbox's network allowlist doesn't
include mospi.gov.in, so the live HTTP calls below have not been executed
end-to-end from here. They will run once deployed. The parsing logic —
the part that was actually at risk of being wrong — has been.
"""
import re
import httpx

MOSPI_BASE = "https://www.mospi.gov.in"
MOSPI_RELEASES_PAGE = f"{MOSPI_BASE}/press-release"  # listing page for latest releases

# Fallback, labelled as such: the real figures fetched directly from
# MoSPI's July 2026 CPI press release (base 2024=100), Annexure-I,
# division code 07 (Transport), Combined column. Used only if the live
# fetch fails, and always reported with live=False + a reason.
_CACHED_TRANSPORT_INDEX = {
    "as_of": "2026-07",
    "base_year": "2024=100",
    "transport_index_combined": 105.63,
    "transport_inflation_yoy_combined": 4.43,
    "source": "MoSPI CPI Press Release, July 2026, Annexure-I, Division 07 (Transport)",
    "source_url": "https://www.mospi.gov.in/uploads/latestReleases/latest_release_1786529680747_3113661d-1a2b-4b9a-af06-b340193ef9a0_Press_Release_CPI_July_2026.pdf",
    "note": "Cached from a real fetch of the actual published July 2026 release; refreshed automatically when the live discovery+parse succeeds.",
}

# Matches the Annexure-I Transport row in MoSPI's standard press-release
# layout: "07 Transport <rural> <urban> <comb_index> <rural_infl> <urban_infl> <comb_infl>"
_TRANSPORT_ROW_PATTERN = re.compile(
    r"07\s+Transport\s+"
    r"(?P<rural_idx>\d{2,3}\.\d{2})\s+"
    r"(?P<urban_idx>\d{2,3}\.\d{2})\s+"
    r"(?P<comb_idx>\d{2,3}\.\d{2})\s+"
    r"(?P<rural_infl>-?\d{1,2}\.\d{2})\s+"
    r"(?P<urban_infl>-?\d{1,2}\.\d{2})\s+"
    r"(?P<comb_infl>-?\d{1,2}\.\d{2})",
    re.MULTILINE,
)


def parse_transport_row(press_release_text: str) -> dict | None:
    """
    Pure parsing function — takes extracted PDF text, returns the
    Transport division's Combined index + inflation, or None if the
    expected row isn't found (e.g. MoSPI changes their layout).
    Kept separate from the network fetch so it's fully unit-testable
    against real fixture text with no network involved.
    """
    match = _TRANSPORT_ROW_PATTERN.search(press_release_text)
    if not match:
        return None
    return {
        "transport_index_combined": float(match.group("comb_idx")),
        "transport_inflation_yoy_combined": float(match.group("comb_infl")),
        "transport_index_rural": float(match.group("rural_idx")),
        "transport_index_urban": float(match.group("urban_idx")),
    }


async def discover_latest_cpi_release_url() -> str | None:
    """Fetches MoSPI's public releases listing and finds the most recent
    CPI press release PDF link. Returns None on any failure."""
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            resp = await client.get(MOSPI_RELEASES_PAGE)
            resp.raise_for_status()
            links = re.findall(r'href="([^"]*Press_Release_CPI[^"]*\.pdf)"', resp.text, re.IGNORECASE)
            if not links:
                return None
            latest = links[0]
            return latest if latest.startswith("http") else f"{MOSPI_BASE}{latest}"
    except Exception:
        return None


async def fetch_and_parse_transport_index() -> dict:
    """
    Full live pipeline: discover the latest release -> download the PDF
    -> extract text -> parse the Transport row. Falls back to the
    labelled cached value (itself sourced from a real fetch) on any
    failure, so the API never raises into the dashboard and never
    silently fabricates a number.
    """
    url = await discover_latest_cpi_release_url()
    if not url:
        return {**_CACHED_TRANSPORT_INDEX, "live": False,
                "reason": "Could not discover the latest release URL from MoSPI's listing page."}

    try:
        import pdfplumber
        import io

        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            pdf_bytes = resp.content

        text = ""
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages[:8]:  # Annexure-I is always in the first ~8 pages
                page_text = page.extract_text() or ""
                text += page_text + "\n"

        parsed = parse_transport_row(text)
        if not parsed:
            return {**_CACHED_TRANSPORT_INDEX, "live": False,
                    "reason": f"Fetched {url} but could not locate the Transport row — MoSPI may have changed layout."}

        return {
            **parsed,
            "as_of": "latest available",
            "source_url": url,
            "live": True,
        }
    except Exception as e:
        return {**_CACHED_TRANSPORT_INDEX, "live": False,
                "reason": f"Live fetch/parse failed ({type(e).__name__}); showing last known real value."}


def compare_apix_to_cpi_transport(apix_value: float, apix_base: float, cpi_data: dict) -> dict:
    """
    Expresses APIx's implied movement alongside MoSPI's own published
    Transport division figures — the literal "augmentation of the CPI"
    the PS is named for.
    """
    apix_pct_from_base = round(((apix_value / apix_base) - 1) * 100, 2)
    return {
        "apix_value": apix_value,
        "apix_pct_change_from_base": apix_pct_from_base,
        "cpi_transport_index": cpi_data.get("transport_index_combined"),
        "cpi_transport_inflation_yoy": cpi_data.get("transport_inflation_yoy_combined"),
        "cpi_as_of": cpi_data.get("as_of"),
        "cpi_is_live": cpi_data.get("live", False),
        "cpi_source_url": cpi_data.get("source_url"),
        "cpi_data_note": cpi_data.get("reason") or cpi_data.get("note"),
        "interpretation": (
            "APIx moves at daily frequency; CPI's Transport division index "
            "is published monthly from manual + online collection. APIx is "
            "designed to lead, not replace, the official monthly figure — "
            "this comparison is the evidence for that claim."
        ),
    }
