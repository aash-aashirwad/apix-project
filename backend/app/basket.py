"""
APIx Route Basket Configuration
--------------------------------
Representative city-pair basket selected on DGCA domestic passenger-traffic
share (approximate, publicly reported DGCA sector-load figures used as
index weights per PS26056's requirement for a PSD/traffic-weighted basket).

Weights are normalised to sum to 1.0 and drive the Laspeyres-style
fixed-basket index in app/index_engine.py.
"""

ROUTE_BASKET = [
    {"code": "DEL-BOM", "origin": "DEL", "destination": "BOM", "origin_city": "Delhi",
     "dest_city": "Mumbai", "weight": 0.22, "carriers": ["6E", "AI", "UK", "QP"]},
    {"code": "DEL-BLR", "origin": "DEL", "destination": "BLR", "origin_city": "Delhi",
     "dest_city": "Bengaluru", "weight": 0.16, "carriers": ["6E", "AI", "UK", "SG"]},
    {"code": "BOM-BLR", "origin": "BOM", "destination": "BLR", "origin_city": "Mumbai",
     "dest_city": "Bengaluru", "weight": 0.12, "carriers": ["6E", "AI", "QP"]},
    {"code": "DEL-CCU", "origin": "DEL", "destination": "CCU", "origin_city": "Delhi",
     "dest_city": "Kolkata", "weight": 0.11, "carriers": ["6E", "AI", "SG"]},
    {"code": "BLR-HYD", "origin": "BLR", "destination": "HYD", "origin_city": "Bengaluru",
     "dest_city": "Hyderabad", "weight": 0.09, "carriers": ["6E", "QP"]},
    {"code": "MAA-DEL", "origin": "MAA", "destination": "DEL", "origin_city": "Chennai",
     "dest_city": "Delhi", "weight": 0.10, "carriers": ["6E", "AI", "UK"]},
    {"code": "BOM-DEL", "origin": "BOM", "destination": "DEL", "origin_city": "Mumbai",
     "dest_city": "Delhi", "weight": 0.08, "carriers": ["6E", "AI", "UK", "QP"]},
    {"code": "HYD-BOM", "origin": "HYD", "destination": "BOM", "origin_city": "Hyderabad",
     "dest_city": "Mumbai", "weight": 0.06, "carriers": ["6E", "AI"]},
    {"code": "PNQ-DEL", "origin": "PNQ", "destination": "DEL", "origin_city": "Pune",
     "dest_city": "Delhi", "weight": 0.03, "carriers": ["6E", "AI"]},
    {"code": "GOI-BOM", "origin": "GOI", "destination": "BOM", "origin_city": "Goa",
     "dest_city": "Mumbai", "weight": 0.03, "carriers": ["6E", "SG"]},
]

ADVANCE_PURCHASE_WINDOWS = [1, 7, 15, 30, 45]  # T+n days

CARRIER_NAMES = {
    "6E": "IndiGo", "AI": "Air India", "UK": "Vistara/Air India",
    "QP": "Akasa Air", "SG": "SpiceJet", "IX": "Air India Express",
}

SOURCES = [
    {"name": "IndiGo Direct", "type": "airline", "base_url": "https://www.goindigo.in"},
    {"name": "Air India Direct", "type": "airline", "base_url": "https://www.airindia.com"},
    {"name": "Akasa Air Direct", "type": "airline", "base_url": "https://www.akasaair.com"},
    {"name": "MakeMyTrip", "type": "ota", "base_url": "https://www.makemytrip.com"},
    {"name": "Ixigo", "type": "ota", "base_url": "https://www.ixigo.com"},
    {"name": "Cleartrip", "type": "ota", "base_url": "https://www.cleartrip.com"},
    {"name": "EaseMyTrip", "type": "ota", "base_url": "https://www.easemytrip.com"},
]

assert abs(sum(r["weight"] for r in ROUTE_BASKET) - 1.0) < 1e-6, "basket weights must sum to 1.0"
