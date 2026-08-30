"""
CPI Contribution Simulator
------------------------------
This is the literal mechanism the PS title asks for — "augmentation of the
Consumer Price Index" — made interactive instead of asserted.

Verified, current fact (not assumed): NSO launched a new CPI series on
12 February 2026 (base year shifted 2012 -> 2024) that, for the first
time, explicitly added airfare — collected from online platforms — as a
named item under the "Transport" COICOP division. Source:
  https://inflationcalculator.in/learn/cpi-basket-india-items/
  https://turnleafinsights.substack.com/p/macroeconomic-insights-india-cpi-5aa

This means PS26056 isn't hypothetical plumbing — NSO has already signalled
airfare belongs in CPI collection; what's missing is exactly what the PS
asks for: a scalable, automated, high-frequency collection method, since
manual collection can't keep pace with dynamic online pricing. That
context is worth leading with in your pitch.

What NSO has NOT published is the item-level weight of airfare *within*
the Transport division (9.43% of the 2024-series Combined CPI) — so this
simulator exposes that as an adjustable assumption rather than pretending
to know a number NSO hasn't released.
"""

# Real, published NSO 2024-series (Combined) COICOP division weight for
# Transport. Source: inflationcalculator.in CPI basket breakdown, citing
# NSO's Feb 2026 base-year revision. Communication (3.10%) is now a
# separate division under the new series and is excluded here since
# airfare sits under Transport, not Communication.
CPI_TRANSPORT_WEIGHT_PCT = 9.43
CPI_SERIES_LABEL = "NSO CPI 2024-base series (Combined), effective Feb 2026"


def simulate_cpi_contribution(
    apix_pct_change: float,
    air_travel_share_of_subgroup_pct: float = 8.0,
    transport_subgroup_weight_pct: float = CPI_TRANSPORT_WEIGHT_PCT,
) -> dict:
    """
    air_travel_share_of_subgroup_pct: what fraction of the Transport &
    Communication sub-group's basket weight air travel itself represents.
    Defaulted to a conservative 8% (air travel is a minority of a
    sub-group dominated by petrol, diesel, local transport, postal,
    telephone charges) — exposed as a parameter precisely because NSO
    doesn't publish this split, so the tool is explicit about the
    assumption rather than hiding it in a hardcoded constant.
    """
    air_travel_weight_in_overall_cpi = (
        transport_subgroup_weight_pct * (air_travel_share_of_subgroup_pct / 100)
    )
    implied_overall_cpi_contribution_pct_points = (
        apix_pct_change * (air_travel_weight_in_overall_cpi / 100)
    )

    return {
        "apix_pct_change_input": round(apix_pct_change, 3),
        "transport_subgroup_weight_pct": transport_subgroup_weight_pct,
        "assumed_air_travel_share_of_subgroup_pct": air_travel_share_of_subgroup_pct,
        "implied_air_travel_weight_in_overall_cpi_pct": round(air_travel_weight_in_overall_cpi, 4),
        "implied_overall_cpi_contribution_pct_points": round(implied_overall_cpi_contribution_pct_points, 5),
        "interpretation": (
            f"A {apix_pct_change:+.2f}% move in APIx, at an assumed "
            f"{air_travel_share_of_subgroup_pct}% air-travel share of the "
            f"{transport_subgroup_weight_pct}%-weighted Transport division "
            f"(2024-base CPI series), implies roughly "
            f"{implied_overall_cpi_contribution_pct_points:+.4f} percentage points "
            f"of movement in the all-India CPI from air travel alone — a figure the "
            f"current monthly manual-collection method cannot isolate at this frequency."
        ),
        "methodology_note": (
            "Transport division weight (9.43%) is NSO's real, published weight "
            "from the 2024-base CPI series (effective Feb 2026), which for the "
            "first time explicitly added airfare collected from online platforms "
            "as a named basket item. The air-travel-share-of-division input is "
            "an assumption, adjustable here, because NSO has not published "
            "airfare's item-level weight within Transport — this is exactly the "
            "granularity gap PS26056 exists to close."
        ),
        "cpi_series_context": CPI_SERIES_LABEL,
    }
