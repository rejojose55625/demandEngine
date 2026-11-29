SIMULATION_YEARS = 10
EXPORT_SIMULATOR_TRUTH = True  # evaluation-only ouput
COUNTRY_NAME = "India"

REGIONS = ["Maharashtra", "Kerala", "Karnataka", "Tamil Nadu", "Delhi", "Gujarat"]
CATEGORIES = ["Electronics", "Clothing", "Grocery"]

BRANDS = {
    "Electronics": ["Samsung", "Sony", "LG"],
    "Clothing": ["Nike", "Adidas", "Puma"],
    "Grocery": ["Amul", "Nestle", "Tata"],
}

# FESTIVALS AND HOLIDAYS
FIXED_HOLIDAYS = {
    "Maharashtra": [
        (1, 26, "Republic Day"),
        (4, 14, "Ambedkar Jayanti"),
        (5, 1, "Maharashtra Day"),
        (8, 15, "Independence Day"),
        (10, 2, "Gandhi Jayanti"),
        (12, 25, "Christmas"),
    ],
    "Kerala": [
        (1, 26, "Republic Day"),
        (8, 15, "Independence Day"),
        (10, 2, "Gandhi Jayanti"),
        (11, 1, "Kerala Piravi"),
        (12, 25, "Christmas"),
    ],
    "Karnataka": [
        (1, 26, "Republic Day"),
        (8, 15, "Independence Day"),
        (10, 2, "Gandhi Jayanti"),
        (11, 1, "Kannada Rajyotsava"),
    ],
    "Tamil Nadu": [
        (1, 14, "Pongal"),
        (1, 15, "Pongal Day2"),
        (1, 26, "Republic Day"),
        (4, 14, "Tamil New Year"),
        (8, 15, "Independence Day"),
        (10, 2, "Gandhi Jayanti"),
        (12, 25, "Christmas"),
    ],
    "Delhi": [
        (1, 26, "Republic Day"),
        (8, 15, "Independence Day"),
        (10, 2, "Gandhi Jayanti"),
        (12, 25, "Christmas"),
    ],
    "Gujarat": [
        (1, 26, "Republic Day"),
        (1, 14, "Uttarayan"),
        (5, 1, "Gujarat Day"),
        (8, 15, "Independence Day"),
        (10, 2, "Gandhi Jayanti"),
    ],
}

# Moveable festivals: regions observing them, and a fallback (month, day)
MOVEABLE_FESTIVALS = {
    "Diwali": {
        "regions": ["Maharashtra", "Karnataka", "Delhi", "Gujarat"],
        "fallback": (11, 1),
    },
    "Onam": {"regions": ["Kerala"], "fallback": (9, 1)},
    "Dasara": {"regions": ["Karnataka"], "fallback": (10, 15)},
    "Navratri": {"regions": ["Delhi", "Gujarat"], "fallback": (10, 1)},
    "Holi": {"regions": ["Delhi"], "fallback": (3, 15)},
}


# Main-day dates. VERIFY against an official calendar before relying on them.
MOVEABLE_FESTIVAL_DATES = {
    "Diwali": {
        2016: (10, 30),
        2017: (10, 19),
        2018: (11, 7),
        2019: (10, 27),
        2020: (11, 14),
        2021: (11, 4),
        2022: (10, 24),
        2023: (11, 12),
        2024: (10, 31),
        2025: (10, 20),
        2026: (11, 8),
    },
    "Onam": {
        2016: (9, 14),
        2017: (9, 4),
        2018: (8, 25),
        2019: (9, 11),
        2020: (8, 31),
        2021: (8, 21),
        2022: (9, 8),
        2023: (8, 29),
        2024: (9, 15),
        2025: (9, 5),
        2026: (8, 26),
    },
    "Dasara": {
        2016: (10, 11),
        2017: (9, 30),
        2018: (10, 19),
        2019: (10, 8),
        2020: (10, 25),
        2021: (10, 15),
        2022: (10, 5),
        2023: (10, 24),
        2024: (10, 12),
        2025: (10, 2),
        2026: (10, 20),
    },
    "Navratri": {
        2016: (10, 1),
        2017: (9, 21),
        2018: (10, 10),
        2019: (9, 29),
        2020: (10, 17),
        2021: (10, 7),
        2022: (9, 26),
        2023: (10, 15),
        2024: (10, 3),
        2025: (9, 22),
        2026: (10, 11),
    },
    "Holi": {
        2016: (3, 24),
        2017: (3, 13),
        2018: (3, 2),
        2019: (3, 21),
        2020: (3, 10),
        2021: (3, 29),
        2022: (3, 18),
        2023: (3, 8),
        2024: (3, 25),
        2025: (3, 14),
        2026: (3, 4),
    },
}

# Shopping window around each festival: (days_before, days_after) the main day
FESTIVAL_WINDOWS = {
    "Diwali": (7, 2),
    "Onam": (7, 2),
    "Dasara": (5, 1),
    "Navratri": (3, 1),
    "Holi": (3, 1),
    "Christmas": (2, 1),
    "Pongal": (3, 1),
    "Uttarayan": (1, 0),
    "Tamil New Year": (1, 0),
}

PRE_PHASE_WEIGHT = 0.5  # share of the main-day boost applied in the run-up
POST_PHASE_WEIGHT = 0.3  # share of the main-day boost applied after the festival

HOLIDAY_BOOSTS = {
    "Diwali": {"Electronics": 2.0, "Clothing": 1.8, "Grocery": 1.5},
    "Onam": {"Electronics": 1.5, "Clothing": 1.6, "Grocery": 1.8},
    "Dasara": {"Electronics": 1.4, "Clothing": 1.5, "Grocery": 1.3},
    "Navratri": {"Electronics": 1.2, "Clothing": 1.7, "Grocery": 1.4},
    "Pongal": {"Electronics": 1.3, "Clothing": 1.4, "Grocery": 1.6},
    "Pongal Day2": {"Electronics": 1.2, "Clothing": 1.3, "Grocery": 1.5},
    "Tamil New Year": {"Electronics": 1.3, "Clothing": 1.5, "Grocery": 1.4},
    "Uttarayan": {"Electronics": 1.1, "Clothing": 1.3, "Grocery": 1.4},
    "Holi": {"Electronics": 1.2, "Clothing": 1.5, "Grocery": 1.3},
    "Christmas": {"Electronics": 1.6, "Clothing": 1.5, "Grocery": 1.3},
    "Republic Day": {"Electronics": 1.1, "Clothing": 1.2, "Grocery": 1.1},
    "Independence Day": {"Electronics": 1.1, "Clothing": 1.2, "Grocery": 1.1},
    "Gandhi Jayanti": {"Electronics": 1.0, "Clothing": 1.0, "Grocery": 1.0},
    "Maharashtra Day": {"Electronics": 1.1, "Clothing": 1.2, "Grocery": 1.1},
    "Kerala Piravi": {"Electronics": 1.1, "Clothing": 1.2, "Grocery": 1.1},
    "Kannada Rajyotsava": {"Electronics": 1.1, "Clothing": 1.3, "Grocery": 1.1},
    "Gujarat Day": {"Electronics": 1.1, "Clothing": 1.2, "Grocery": 1.1},
    "Ambedkar Jayanti": {"Electronics": 1.0, "Clothing": 1.1, "Grocery": 1.0},
}


FESTIVAL_INTENSITY_MAP = {
    "Diwali": 10,
    "Onam": 8,
    "Navratri": 7,
    "Dasara": 7,
    "Pongal": 7,
    "Holi": 6,
    "Tamil New Year": 6,
    "Christmas": 6,
    "Pongal Day2": 5,
    "Uttarayan": 5,
    "Independence Day": 4,
    "Republic Day": 3,
    "Maharashtra Day": 3,
    "Kerala Piravi": 3,
    "Kannada Rajyotsava": 3,
    "Gujarat Day": 3,
    "Gandhi Jayanti": 2,
    "Ambedkar Jayanti": 2,
}

# ============================================================
# STORES, CITIES, WEATHER
# ============================================================
STORE_NAME_TEMPLATES = {
    "Mumbai": [
        "Andheri Mart",
        "Bandra Hub",
        "Dadar Central",
        "Kurla Square",
        "Borivali Plaza",
    ],
    "Pune": [
        "Shivaji Nagar Store",
        "Kothrud Market",
        "Hinjewadi Outlet",
        "Wakad Bazaar",
    ],
    "Nagpur": ["Sitabuldi Center", "Dharampeth Market", "Wardha Road Store"],
    "Kochi": ["MG Road Kochi", "Edapally Junction", "Aluva Outlet", "Fort Kochi Store"],
    "Trivandrum": ["Palayam Market", "Kowdiar Store", "Pattom Outlet"],
    "Bangalore": [
        "Koramangala Hub",
        "Indiranagar Mart",
        "Whitefield Store",
        "HSR Layout",
    ],
    "Mysore": ["Chamundi Mart", "Devaraja Market", "Gokulam Store"],
    "Chennai": ["Anna Nagar Mall", "T Nagar Market", "Adyar Store", "Velachery Hub"],
    "Coimbatore": ["RS Puram Store", "Gandhipuram Market", "Peelamedu Outlet"],
    "New Delhi": [
        "Connaught Place",
        "Lajpat Nagar Hub",
        "Karol Bagh Mart",
        "Saket Store",
        "Rajouri Store",
    ],
    "Ahmedabad": [
        "CG Road Store",
        "Satellite Mart",
        "Navrangpura Hub",
        "Maninagar Outlet",
    ],
    "Surat": ["Adajan Market", "Ring Road Store", "Varachha Hub"],
}

CITIES_RAW = {
    "Maharashtra": {
        "Mumbai": {
            "population_density": 20000,
            "gdp_per_capita": 210000,
            "mall_count": 24,
            "metro": True,
        },
        "Pune": {
            "population_density": 8000,
            "gdp_per_capita": 180000,
            "mall_count": 14,
            "metro": True,
        },
        "Nagpur": {
            "population_density": 4000,
            "gdp_per_capita": 120000,
            "mall_count": 6,
            "metro": False,
        },
    },
    "Kerala": {
        "Kochi": {
            "population_density": 5800,
            "gdp_per_capita": 160000,
            "mall_count": 9,
            "metro": True,
        },
        "Trivandrum": {
            "population_density": 4800,
            "gdp_per_capita": 150000,
            "mall_count": 7,
            "metro": False,
        },
    },
    "Karnataka": {
        "Bangalore": {
            "population_density": 11000,
            "gdp_per_capita": 250000,
            "mall_count": 28,
            "metro": True,
        },
        "Mysore": {
            "population_density": 3500,
            "gdp_per_capita": 110000,
            "mall_count": 5,
            "metro": False,
        },
    },
    "Tamil Nadu": {
        "Chennai": {
            "population_density": 14000,
            "gdp_per_capita": 200000,
            "mall_count": 20,
            "metro": True,
        },
        "Coimbatore": {
            "population_density": 5500,
            "gdp_per_capita": 140000,
            "mall_count": 8,
            "metro": False,
        },
    },
    "Delhi": {
        "New Delhi": {
            "population_density": 11000,
            "gdp_per_capita": 350000,
            "mall_count": 35,
            "metro": True,
        },
    },
    "Gujarat": {
        "Ahmedabad": {
            "population_density": 9000,
            "gdp_per_capita": 190000,
            "mall_count": 16,
            "metro": True,
        },
        "Surat": {
            "population_density": 7500,
            "gdp_per_capita": 170000,
            "mall_count": 10,
            "metro": True,
        },
    },
}

GDP_GROWTH = 0.06
POP_GROWTH_RANGE = (0.01, 0.03)

# Premium store rule: city GDP per capita above threshold AND store size above threshold
PREMIUM_GDP_THRESHOLD = 180000
PREMIUM_SIZE_SQFT = 4000

# city: {month_bucket: (temp_mean, temp_std, rain_mean, rain_std, humidity_mean)}
# Buckets: 1 = Jan-Feb, 2 = Mar-May, 3 = Jun-Sep (monsoon), 4 = Oct-Dec
CITY_WEATHER_PROFILES = {
    "Mumbai": {
        1: (27, 2, 0, 0, 65),
        2: (33, 3, 0, 1, 60),
        3: (29, 3, 15, 10, 80),
        4: (28, 2, 5, 5, 72),
    },
    "Pune": {
        1: (26, 3, 0, 0, 55),
        2: (35, 4, 0, 1, 45),
        3: (28, 4, 8, 8, 70),
        4: (26, 3, 3, 4, 60),
    },
    "Nagpur": {
        1: (25, 4, 0, 0, 55),
        2: (40, 4, 0, 1, 40),
        3: (31, 4, 10, 8, 65),
        4: (27, 4, 2, 3, 55),
    },
    "Kochi": {
        1: (30, 2, 5, 5, 78),
        2: (33, 2, 5, 5, 72),
        3: (28, 2, 30, 15, 90),
        4: (29, 2, 20, 10, 85),
    },
    "Trivandrum": {
        1: (30, 2, 5, 5, 76),
        2: (33, 2, 5, 5, 70),
        3: (27, 2, 25, 12, 88),
        4: (29, 2, 15, 8, 82),
    },
    "Bangalore": {
        1: (24, 3, 0, 0, 55),
        2: (32, 4, 3, 3, 50),
        3: (25, 3, 12, 8, 70),
        4: (24, 3, 5, 5, 62),
    },
    "Mysore": {
        1: (24, 3, 0, 0, 52),
        2: (33, 4, 2, 3, 48),
        3: (25, 3, 10, 8, 68),
        4: (24, 3, 5, 5, 60),
    },
    "Chennai": {
        1: (28, 2, 2, 2, 72),
        2: (36, 3, 1, 2, 65),
        3: (30, 3, 5, 5, 78),
        4: (27, 2, 20, 12, 82),
    },
    "Coimbatore": {
        1: (26, 3, 1, 2, 62),
        2: (34, 4, 1, 2, 55),
        3: (27, 3, 8, 7, 72),
        4: (25, 3, 8, 8, 68),
    },
    "New Delhi": {
        1: (16, 5, 1, 1, 70),
        2: (38, 5, 0, 1, 40),
        3: (32, 4, 10, 8, 65),
        4: (22, 5, 2, 3, 55),
    },
    "Ahmedabad": {
        1: (22, 4, 0, 0, 55),
        2: (40, 4, 0, 1, 38),
        3: (31, 4, 12, 8, 65),
        4: (26, 4, 1, 2, 52),
    },
    "Surat": {
        1: (25, 3, 0, 0, 60),
        2: (37, 4, 0, 1, 48),
        3: (30, 3, 18, 10, 78),
        4: (27, 3, 5, 5, 65),
    },
}
WEATHER_PERSISTENCE = 0.7  # AR(1) coefficient: 1.0 = frozen, 0.0 = independent days


# ============================================================
# PRODUCTS & PRICING
# ============================================================
# reference_price is the list price in the first simulated year. PBASE demand is calibrated at it.
PRODUCT_PRICE_RANGES = {
    "Electronics": (20000, 60000),
    "Clothing": (1000, 5000),
    "Grocery": (50, 500),
}
PRODUCT_BASE_DEMAND_RANGES = {
    "Electronics": (5, 20),
    "Clothing": (10, 40),
    "Grocery": (30, 100),
}

# Annual list-price change, applied once per calendar year (prices are global, not per store)
ANNUAL_PRICE_INFLATION = {"Electronics": -0.02, "Clothing": 0.04, "Grocery": 0.06}

# Own-price elasticity. Demand factor = (list price x (1 - discount) / reference price) ** elasticity
PRICE_ELASTICITY = {"Electronics": -1.3, "Clothing": -1.0, "Grocery": -0.5}

# Unit cost is generated once per product from this category-specific share of reference price.
# It is a synthetic supplier acquisition cost, not an ML-engineered feature.
COST_RATIO_RANGE = {
    "Electronics": (0.68, 0.82),
    "Clothing": (0.45, 0.62),
    "Grocery": (0.72, 0.88),
}

# Share of sold units returned on the same simulated day; returns are resalable and restocked.
RETURN_RATE = {"Electronics": 0.015, "Clothing": 0.045, "Grocery": 0.008}

# Lifecycle
PRODUCT_LAUNCH_LATE_PROB = 0.20
PRODUCT_DISCONTINUE_PROB = 0.15
PRODUCT_RAMP_DAYS = 180
PRODUCT_DECLINE_DAYS = 365
PRODUCT_DECLINE_LOSS = 0.6
PRODUCT_MIN_LIFE_DAYS = 60  # minimum time a product stays on market after ramp-up

# ============================================================
# PROMOTIONS
# ============================================================
# Index 0 is the HIGHEST priority. Overlapping campaigns resolve to the higher-priority one.
PROMO_PRIORITY = [
    "Clearance",
    "BOGO",
    "Discount_Sale",
    "Launch_Offer",
    "Loyalty_Points",
]

# Shelf-price discount (drives the own-price elasticity response)
PROMO_DISCOUNT = {
    "None": 0.0,
    "Discount_Sale": 0.15,
    "BOGO": 0.25,
    "Clearance": 0.30,
    "Launch_Offer": 0.10,
    "Loyalty_Points": 0.05,
}

# Non-price marketing lift, kept small to avoid double counting the discount
PROMO_MARKETING_LIFT = {
    "None": 1.0,
    "Discount_Sale": 1.05,
    "BOGO": 1.05,
    "Clearance": 1.00,
    "Launch_Offer": 1.10,
    "Loyalty_Points": 1.03,
}

# SEASONALITY, WEEKENDS, GROWTH
CATEGORY_SEASONALITY = {  # 12 monthly multipliers, Jan..Dec
    "Electronics": [0.95, 0.95, 1.0, 0.95, 0.95, 0.9, 0.9, 0.9, 0.95, 1.0, 1.05, 1.15],
    "Clothing": [1.1, 1.0, 1.0, 0.95, 0.9, 0.85, 0.85, 0.9, 0.95, 1.0, 1.05, 1.15],
    "Grocery": [1.0, 0.98, 1.0, 1.0, 1.0, 0.98, 0.98, 1.0, 1.0, 1.0, 1.02, 1.05],
}
CATEGORY_WEEKEND_BOOST = {"Electronics": 1.25, "Clothing": 1.30, "Grocery": 1.10}
SALARY_BOOST = {
    "Electronics": 1.20,
    "Clothing": 1.15,
    "Grocery": 1.05,
}  # days 1-10 of month
CATEGORY_GROWTH_RANGE = {
    "Electronics": (0.05, 0.12),
    "Clothing": (0.03, 0.09),
    "Grocery": (0.04, 0.07),
}

# COMPETITION
COMPETITOR_TYPES = {
    "Hypermarket": {"Electronics": 0.6, "Clothing": 0.7, "Grocery": 1.0},
    "Specialty": {"Electronics": 1.0, "Clothing": 0.4, "Grocery": 0.1},
    "Brand_Outlet": {"Electronics": 0.3, "Clothing": 1.0, "Grocery": 0.1},
}
COMPETITORS_PER_CITY = (2, 5)  # [low, high) for rng.integers
COMPETITOR_ENTRY_PROB = 0.20
COMPETITOR_EXIT_PROB = 0.15
COMPETITOR_RADIUS_KM = 5.0  # competitors beyond this distance have no effect
COMPETITOR_PRICE_VOLATILITY = (
    0.008  # daily shock std dev (log scale), common to all products in a category
)
COMPETITOR_MEAN_REVERSION = 0.05
COMPETITOR_PRODUCT_NOISE = (
    0.03  # product-level log deviation of a competitor's price from ours
)
# Competitor price index = overlap- and distance-weighted average of (competitor price / our list price).
# Demand response is COMP_CROSS_ELASTICITY applied to that index. Own discounts are NOT included here.
COMP_CROSS_ELASTICITY = 0.3
COMP_COUNT_PENALTY = (
    0.03  # demand loss per effective (overlap- and distance-weighted) competitor
)

# STORE LIFECYCLE & SEGMENTS
STORE_NEW_OPEN_PROB = 0.15
STORE_CLOSE_PROB = 0.08
STORE_MIN_LIFE_DAYS = 60  # minimum days between opening and closing
RENOVATION_PROB = 0.25
RENOVATION_SIZE_FACTOR = (1.10, 1.40)
INFRA_EVENT_PROB_PER_CITY = 0.15
INFRA_FOOTFALL_BONUS = (5, 15)

SEGMENT_PROFILES = {
    "residential": {
        "prob": 0.30,
        "basket_mult": 1.0,
        "footfall_mult": 1.00,
        "online_ratio": 0.18,
        "repeat_ratio": 0.45,
        "age_group": "25-44 families",
        "items_per_txn": 4.2,
    },
    "commercial": {
        "prob": 0.25,
        "basket_mult": 1.1,
        "footfall_mult": 1.20,
        "online_ratio": 0.12,
        "repeat_ratio": 0.35,
        "age_group": "25-40 working",
        "items_per_txn": 3.5,
    },
    "student": {
        "prob": 0.15,
        "basket_mult": 0.8,
        "footfall_mult": 1.10,
        "online_ratio": 0.30,
        "repeat_ratio": 0.55,
        "age_group": "18-24",
        "items_per_txn": 2.8,
    },
    "office": {
        "prob": 0.20,
        "basket_mult": 1.2,
        "footfall_mult": 1.00,
        "online_ratio": 0.22,
        "repeat_ratio": 0.40,
        "age_group": "28-45 professionals",
        "items_per_txn": 3.8,
    },
    "mixed": {
        "prob": 0.10,
        "basket_mult": 1.0,
        "footfall_mult": 1.05,
        "online_ratio": 0.20,
        "repeat_ratio": 0.45,
        "age_group": "mixed",
        "items_per_txn": 3.9,
    },
}
CUSTOMER_FOOTFALL_BASE = 300
CUSTOMER_BASE_CONVERSION = 0.22

# ASSORTMENT & SUPPLY CHAIN
ASSORTMENT_AVAILABILITY_PROB = 0.80
DELIST_PROB = 0.05

# brand: (supplier reliability, extra lead time in days)
BRAND_SUPPLIER_PROFILE = {
    "Samsung": (0.97, 1),
    "Sony": (0.93, 2),
    "LG": (0.95, 1),
    "Nike": (0.96, 2),
    "Adidas": (0.94, 2),
    "Puma": (0.92, 3),
    "Amul": (0.98, 1),
    "Nestle": (0.95, 2),
    "Tata": (0.96, 1),
}
SUPPLIER_DISRUPTION_DAILY_PROB = 0.01
DISRUPTION_EXTRA_DAYS = (2, 6)

REVIEW_PERIOD_DAYS = 7
SERVICE_Z = 1.65
DEMAND_CV = 0.30
DEMAND_EMA_ALPHA = 0.10
INITIAL_STOCK_DAYS = 10  # opening stock loaded when an assortment pair first activates
