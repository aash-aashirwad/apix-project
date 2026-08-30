"""
Real text extracted from MoSPI's actual published CPI press release,
July 2026 (base 2024=100), fetched 2026-08-22:
https://www.mospi.gov.in/uploads/latestReleases/latest_release_1786529680747_3113661d-1a2b-4b9a-af06-b340193ef9a0_Press_Release_CPI_July_2026.pdf

Used as a test fixture so the parser in app/cpi_client.py is verified
against genuine government document formatting, not an invented sample.
"""

REAL_CPI_JULY_2026_ANNEXURE_I_EXCERPT = """
Annexure- I
All India General (Rural, Urban and Combined) division wise indices and inflation for July, 2026
(Provisional)
Division
code Division name Index Inflation
Rural Urban Comb. Rural Urban Comb.
(i) (ii) (iii) (iv) (v) (vi) (vii) (viii)
01 Food and beverages
108.97 109.33 109.10 5.53 4.75 5.24
02 Paan, tobacco and intoxicants
108.07 108.42 108.18 4.55 5.32 4.79
03 Clothing and footwear
109.47 106.80 108.45 3.97 2.41 3.38
04 Housing, water, electricity,
gas and other fuels 104.61 103.40 103.85 2.47 1.98 2.16
05
Furnishings, household
equipment and routine
household maintenance 105.62 104.66 105.21 2.79 1.88 2.40
06 Health
104.49 105.15 104.75 1.33 1.37 1.34
07 Transport
105.73 105.51 105.63 4.49 4.37 4.43
08 Information and
communication 104.55 103.89 104.26 0.76 0.46 0.63
09 Recreation, sport and culture
104.94 104.04 104.49 2.00 1.28 1.64
10 Education services
107.17 109.51 108.58 2.83 4.17 3.64
11 Restaurants and
accommodation services 112.04 113.24 112.68 7.77 7.68 7.72
13
Personal care, social
protection and miscellaneous
goods and services 124.28 122.50 123.51 15.57 13.74 14.77
All India 108.34 107.45 107.94 4.84 3.96 4.45
Note: Comb.: Combined
"""
