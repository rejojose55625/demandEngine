# run_generation.py
# ============================================================
# Retail demand simulator
#   1. Calendar and master data
#   2. Environment: weather, festivals, competitors, lifecycles
#   3. Daily simulation: sequential inventory and replenishment
#   4. Store-day behavioural features
#   5. Master and relationship tables
#   6. Validation
#
# Observed business exports do not contain latent demand or lost sales.
# Optional simulator truth is written to a separate evaluation-only file.
#
# Conventions
#   - Dates are ISO strings (YYYY-MM-DD).
#   - effective_from, opening_date and open_date are INCLUSIVE.
#   - effective_to, closing_date, close_date and discontinuation_date are EXCLUSIVE
#     (the first day on which the record no longer applies).
#   - A null end date means "still valid at the end of the simulated horizon".
#   - store_events.store_id is null for city-wide events.
#   - Entities that predate the simulation retain their actual start dates where
#     known; the simulated history is left-censored at the window boundary.
#   - Orders still in transit at the horizon end are right-censored (order_status = "open").
# ============================================================
import os
import numpy as np
import pandas as pd
from datetime import date, datetime
from config import *

SEED = 42
rng = np.random.default_rng(SEED)
OUT = "data/generated"
os.makedirs(OUT, exist_ok=True)

SALES_PATH = f"{OUT}/sales_data.csv"
INV_PATH = f"{OUT}/inventory_daily.csv"
TRUTH_PATH = f"{OUT}/sim_truth_daily.csv"

# ---- Explicit schemas, so that empty tables keep their columns ----
SALES_COLS = [
    "sales_id",
    "date",
    "store_id",
    "product_id",
    "promo_id",
    "promo_type",
    "list_price",
    "discount_pct",
    "final_price",
    "sales_qty",
    "returns_qty",
    "net_sales_qty",
    "unit_cost",
    "cogs",
    "sales_revenue",
    "gross_profit",
    "gross_margin_pct",
    "competitor_price_index",
    "local_competitor_count",
]
INV_COLS = [
    "date",
    "store_id",
    "product_id",
    "opening_inventory",
    "received_qty",
    "returned_qty",
    "sold_qty",
    "adjustment_qty",
    "closing_inventory",
    "on_order_qty",
    "reorder_point",
    "safety_stock",
    "out_of_stock_at_close_flag",
]
TRUTH_COLS = ["date", "store_id", "product_id", "true_demand", "lost_sales"]
ORDER_COLS = [
    "order_id",
    "order_type",
    "store_id",
    "product_id",
    "supplier_id",
    "order_date",
    "expected_arrival",
    "order_qty",
    "actual_arrival",
    "received_qty",
    "order_status",
]
ATTR_COLS = [
    "store_attribute_id",
    "store_id",
    "effective_from",
    "effective_to",
    "store_size_sqft",
    "in_mall",
    "parking_available",
    "online_pickup_point",
    "area_type",
    "premium_store_flag",
    "avg_basket_size",
]
EVENT_COLS = ["event_date", "store_id", "city_id", "event_type", "impact"]


# ============================================================
# HELPERS
# ============================================================
def write_csv(df, name):
    df.to_csv(f"{OUT}/{name}", index=False)


def frame(rows, cols):
    return pd.DataFrame(rows, columns=cols)


def init_csv(path, cols):
    pd.DataFrame(columns=cols).to_csv(path, index=False)


def append_rows(df, path, cols):
    df[cols].to_csv(path, mode="a", header=False, index=False)


def month_bucket(m):
    if m in (1, 2):
        return 1
    if m in (3, 4, 5):
        return 2
    if m in (6, 7, 8, 9):
        return 3
    return 4


def fmt(ts):
    return None if ts is None or pd.isna(ts) else pd.Timestamp(ts).strftime("%Y-%m-%d")


# ============================================================
# 1. TIMELINE
# ============================================================
TODAY = date.today()
END_YEAR = TODAY.year - 1
START_YEAR = END_YEAR - SIMULATION_YEARS + 1
dates = pd.date_range(f"{START_YEAR}-01-01", f"{END_YEAR}-12-31", freq="D")
T = len(dates)
START = dates[0]
DAY = np.arange(T)
DATE_STR = dates.strftime("%Y-%m-%d").to_numpy()
YEARS_FRAC = DAY / 365.25
YEARS_INT = dates.year.to_numpy() - START_YEAR
MONTH = dates.month.to_numpy() - 1
IS_WEEKEND = dates.dayofweek.to_numpy() >= 5
SALARY_DAY = dates.day.to_numpy() <= 10
JAN1 = np.where((dates.month == 1) & (dates.day == 1))[0]
BUCKET = np.array([month_bucket(m) for m in dates.month])
# Calendar-aligned index of the same date one year earlier (-1 if before the horizon)
LY_IDX = dates.get_indexer(dates - pd.DateOffset(years=1))


def dstr(idx):
    idx = int(idx)
    return DATE_STR[idx] if 0 <= idx < T else None


CAT_IDX = {c: i for i, c in enumerate(CATEGORIES)}
N_CAT = len(CATEGORIES)
ELAST = np.array([PRICE_ELASTICITY[c] for c in CATEGORIES])
WEEKEND_BOOST = np.array([CATEGORY_WEEKEND_BOOST[c] for c in CATEGORIES])
SALARY_ARR = np.array([SALARY_BOOST[c] for c in CATEGORIES])
SEASON = np.array([CATEGORY_SEASONALITY[c] for c in CATEGORIES])


# ============================================================
# 2. MASTER DATA: COUNTRY, REGIONS, CITIES, CATEGORIES, BRANDS
# ============================================================
countries_df = pd.DataFrame({"country_id": [1], "country_name": [COUNTRY_NAME]})
regions_df = pd.DataFrame(
    {
        "region_id": np.arange(1, len(REGIONS) + 1),
        "region_name": REGIONS,
        "country_id": 1,
    }
)
REGION_ID = dict(zip(regions_df.region_name, regions_df.region_id))
N_REG = len(REGIONS)

cities = []
for region, cdict in CITIES_RAW.items():
    for city, a in cdict.items():
        cities.append(
            {
                "city_id": len(cities) + 1,
                "city_name": city,
                "region_id": REGION_ID[region],
                "population_density_base": a["population_density"],
                "gdp_per_capita_base": a["gdp_per_capita"],
                "mall_count": a["mall_count"],
                "is_metro": int(a["metro"]),
                "pop_growth_rate": round(float(rng.uniform(*POP_GROWTH_RANGE)), 4),
            }
        )
cities_df = pd.DataFrame(cities)
N_CITY = len(cities_df)
CITY_IDX = {c: i for i, c in enumerate(cities_df.city_name)}

POP = (
    cities_df.population_density_base.values[:, None]
    * (1 + cities_df.pop_growth_rate.values[:, None]) ** YEARS_FRAC[None, :]
)
GDP = (
    cities_df.gdp_per_capita_base.values[:, None]
    * (1 + GDP_GROWTH) ** YEARS_FRAC[None, :]
)

categories_df = pd.DataFrame(
    {"category_id": np.arange(1, N_CAT + 1), "category_name": CATEGORIES}
)
brand_rows = []
for cat in CATEGORIES:
    for b in BRANDS[cat]:
        brand_rows.append(
            {
                "brand_id": len(brand_rows) + 1,
                "brand_name": b,
                "category_id": CAT_IDX[cat] + 1,
            }
        )
brands_df = pd.DataFrame(brand_rows)
BRAND_ID = dict(zip(brands_df.brand_name, brands_df.brand_id))

dim_date = pd.DataFrame(
    {
        "date_id": [int(s.replace("-", "")) for s in DATE_STR],
        "full_date": DATE_STR,
        "day": dates.day.to_numpy(),
        "month": dates.month.to_numpy(),
        "quarter": dates.quarter.to_numpy(),
        "year": dates.year.to_numpy(),
        "weekday_name": dates.day_name().to_numpy(),
        "is_weekend": IS_WEEKEND.astype(int),
        "financial_year": [
            f"FY{y}-{str(y + 1)[-2:]}"
            for y in np.where(dates.month >= 4, dates.year, dates.year - 1)
        ],
    }
)


# ============================================================
# 3. WEATHER (AR(1) persistence per city)
# ============================================================
def simulate_weather():
    temp = np.zeros((N_CITY, T))
    rain = np.zeros((N_CITY, T))
    hum = np.zeros((N_CITY, T))
    rho = WEATHER_PERSISTENCE
    s = np.sqrt(1 - rho**2)
    for ci, city in enumerate(cities_df.city_name):
        prof = CITY_WEATHER_PROFILES.get(city, CITY_WEATHER_PROFILES["Bangalore"])
        zt = zr = zh = 0.0
        for t in range(T):
            tm, ts, rm, rs, hm = prof[BUCKET[t]]
            zt = rho * zt + s * rng.standard_normal()
            zr = rho * zr + s * rng.standard_normal()
            zh = rho * zh + s * rng.standard_normal()
            temp[ci, t] = round(tm + ts * zt, 1)
            rain[ci, t] = round(max(0.0, rm + rs * zr), 1)
            hum[ci, t] = int(np.clip(hm + 8 * zh, 20, 100))
    cond = np.select(
        [rain > 20, rain > 5, hum > 80, temp < 15],
        ["Stormy", "Rainy", "Cloudy", "Foggy"],
        default="Sunny",
    )
    return temp, rain, hum, cond


TEMP, RAIN, HUM, COND = simulate_weather()


def weather_modifiers():
    WM = np.ones((N_CAT, N_CITY, T))
    e = np.where(RAIN > 20, 0.7, np.where(RAIN > 5, 0.85, 1.0))
    WM[0] = np.where(COND == "Stormy", e * 0.75, e)  # Electronics
    c = np.where(RAIN > 10, 0.8, 1.0)
    c = np.where(TEMP > 38, c * 0.85, c)
    WM[1] = np.where(TEMP < 15, c * 1.15, c)  # Clothing
    g = np.where(RAIN > 20, 1.2, np.where(RAIN > 5, 1.1, 1.0))
    WM[2] = np.where(COND == "Stormy", g * 1.25, g)  # Grocery
    return WM


WM = weather_modifiers()


# ============================================================
# 4. FESTIVAL CALENDAR (per region, per category, per day)
# ============================================================
FEST_BOOST = np.ones((N_REG, N_CAT, T))
FEST_INTENSITY = np.zeros((N_REG, T), dtype=int)
FEST_NAME = np.full((N_REG, T), "", dtype=object)
IS_HOLIDAY = np.zeros((N_REG, T), dtype=int)


def apply_festival(r, anchor, name):
    off = (anchor - START).days
    pre, post = FESTIVAL_WINDOWS.get(name, (0, 0))
    intensity = FESTIVAL_INTENSITY_MAP.get(name, 0)
    boosts = HOLIDAY_BOOSTS.get(name, {})
    for k in range(-pre, post + 1):
        t = off + k
        if not 0 <= t < T:
            continue
        phase = 1.0 if k == 0 else (PRE_PHASE_WEIGHT if k < 0 else POST_PHASE_WEIGHT)
        for ci, cat in enumerate(CATEGORIES):
            f = 1 + (boosts.get(cat, 1.0) - 1) * phase
            FEST_BOOST[r, ci, t] = max(FEST_BOOST[r, ci, t], f)
        if k == 0:
            IS_HOLIDAY[r, t] = 1
            if intensity >= FEST_INTENSITY[r, t]:
                FEST_INTENSITY[r, t] = intensity
                FEST_NAME[r, t] = name


def anchor_for(name, year):
    if year in MOVEABLE_FESTIVAL_DATES.get(name, {}):
        m, d = MOVEABLE_FESTIVAL_DATES[name][year]
    else:
        m, d = MOVEABLE_FESTIVALS[name]["fallback"]
    return pd.Timestamp(year=year, month=m, day=d)


YEARS = range(START_YEAR, TODAY.year + 1)
for region, hols in FIXED_HOLIDAYS.items():
    r = REGION_ID[region] - 1
    for y in YEARS:
        for m, d, name in hols:
            apply_festival(r, pd.Timestamp(year=y, month=m, day=d), name)
for name, cfg in MOVEABLE_FESTIVALS.items():
    for region in cfg["regions"]:
        r = REGION_ID[region] - 1
        for y in YEARS:
            apply_festival(r, anchor_for(name, y), name)


# ============================================================
# 5. STORES (lifecycle, attribute history, traffic)
# ============================================================
def assign_store_names(city, n):
    templates = list(
        STORE_NAME_TEMPLATES.get(city, [f"{city} Store {i + 1}" for i in range(10)])
    )
    rng.shuffle(templates)
    return [
        templates[i] if i < len(templates) else f"{city} Outlet {i + 1}"
        for i in range(n)
    ]


AREA_TYPES = list(SEGMENT_PROFILES)
AREA_PROBS = [SEGMENT_PROFILES[a]["prob"] for a in AREA_TYPES]

store_info, store_attr_rows, store_event_rows = [], [], []
for _, c in cities_df.iterrows():
    city_idx = CITY_IDX[c.city_name]
    for name in assign_store_names(c.city_name, int(rng.integers(2, 5))):
        sid = len(store_info) + 1
        in_mall = int(rng.random() < min(0.8, c.mall_count / 40))
        size0 = int(rng.integers(3000, 10000) if in_mall else rng.integers(500, 4000))
        area = AREA_TYPES[int(rng.choice(len(AREA_TYPES), p=AREA_PROBS))]
        seg = SEGMENT_PROFILES[area]
        parking = int(rng.random() < (0.95 if in_mall else 0.8))
        pickup = int(rng.random() < 0.5)
        reno_factor = round(float(rng.uniform(*RENOVATION_SIZE_FACTOR)), 2)
        size_post = int(round(size0 * reno_factor))
        premium0 = int(
            c.gdp_per_capita_base > PREMIUM_GDP_THRESHOLD and size0 > PREMIUM_SIZE_SQFT
        )
        premium_post = int(
            c.gdp_per_capita_base > PREMIUM_GDP_THRESHOLD
            and size_post > PREMIUM_SIZE_SQFT
        )
        lead = int(rng.integers(1, 5)) if c.is_metro else int(rng.integers(3, 10))
        basket = int(
            rng.integers(500, 2000)
            * (1.4 if premium0 else 1.0)
            * (1.2 if c.is_metro else 0.9)
            * seg["basket_mult"]
        )
        base_traffic = (
            (c.population_density_base / 20000) * 40
            + (30 if in_mall else 0)
            + (15 if c.is_metro else 0)
            + float(rng.integers(-5, 10))
        )

        # --- Opening: stores opened before the window are left-censored at the start date
        init_age = int(rng.integers(1, 15))
        if T > 400 and rng.random() < STORE_NEW_OPEN_PROB:
            open_idx = int(rng.integers(30, T - 365))
            opening_date = dates[open_idx]
        else:
            open_idx = 0
            opening_date = START - pd.DateOffset(years=init_age)

        # --- Closing (exclusive) ----------------------------------------
        close_idx = T + 1
        if rng.random() < STORE_CLOSE_PROB:
            lo = max(open_idx + STORE_MIN_LIFE_DAYS, T // 2)
            hi = T - 60
            if lo < hi:
                close_idx = int(rng.integers(lo, hi))

        # --- Renovation, always inside the active period -----------------
        reno_idx = T + 1
        if rng.random() < RENOVATION_PROB:
            lo = open_idx + 30
            hi = min(close_idx, T) - 30
            if lo < hi:
                reno_idx = int(rng.integers(lo, hi))

        closing_date = dates[close_idx] if close_idx < T else None
        reno_date = dates[reno_idx] if reno_idx < T else None

        # --- Attribute history: periods are [effective_from, effective_to) --
        periods = [
            (
                opening_date,
                reno_date if reno_date is not None else closing_date,
                size0,
                premium0,
            )
        ]
        if reno_date is not None:
            periods.append((reno_date, closing_date, size_post, premium_post))
        for f, to, sz, pm in periods:
            store_attr_rows.append(
                {
                    "store_attribute_id": len(store_attr_rows) + 1,
                    "store_id": sid,
                    "effective_from": fmt(f),
                    "effective_to": fmt(to),
                    "store_size_sqft": sz,
                    "in_mall": in_mall,
                    "parking_available": parking,
                    "online_pickup_point": pickup,
                    "area_type": area,
                    "premium_store_flag": pm,
                    "avg_basket_size": basket,
                }
            )
        if reno_date is not None:
            store_event_rows.append(
                {
                    "event_date": fmt(reno_date),
                    "store_id": sid,
                    "city_id": int(c.city_id),
                    "event_type": "renovation_expansion",
                    "impact": reno_factor,
                }
            )

        store_info.append(
            {
                "store_id": sid,
                "store_name": name,
                "store_code": f"ST{sid:04d}",
                "city_id": int(c.city_id),
                "city_idx": city_idx,
                "region_idx": int(c.region_id) - 1,
                "opening_date": fmt(opening_date),
                "closing_date": fmt(closing_date),
                "open_idx": open_idx,
                "close_idx": close_idx,
                "reno_idx": reno_idx,
                "open_off": (opening_date - START).days,
                "in_mall": in_mall,
                "parking": parking,
                "online_pickup": pickup,
                "area_type": area,
                "premium0": premium0,
                "premium_post": premium_post,
                "size0": size0,
                "size_post": size_post,
                "basket": basket,
                "lead": lead,
                "base_traffic": base_traffic,
                "age_group": seg["age_group"],
            }
        )

SI = pd.DataFrame(store_info)
S = len(SI)
S_CITY = SI.city_idx.values
S_REG = SI.region_idx.values
S_OPEN = SI.open_idx.values
S_CLOSE = SI.close_idx.values
S_RENO = SI.reno_idx.values
S_OPEN_OFF = SI.open_off.values
S_LEAD = SI.lead.values
S_MALL = SI.in_mall.values
S_PARK = SI.parking.values
S_PICKUP = SI.online_pickup.values
S_AGE_GROUP = SI.age_group.values
S_BASE_TRAFFIC = SI.base_traffic.values.astype(float)
S_PREM0 = SI.premium0.values
S_PREM_POST = SI.premium_post.values
S_SIZE0 = SI.size0.values
S_SIZE_POST = SI.size_post.values

OPEN = (DAY[None, :] >= S_OPEN[:, None]) & (DAY[None, :] < S_CLOSE[:, None])  # (S,T)
RENO_MASK = DAY[None, :] >= S_RENO[:, None]
PREM_T = np.where(RENO_MASK, S_PREM_POST[:, None], S_PREM0[:, None])
SIZE_T = np.where(RENO_MASK, S_SIZE_POST[:, None], S_SIZE0[:, None])

# Infrastructure events raise foot traffic city-wide from a date onward (store_id is null)
INFRA = np.zeros((S, T))
store_events_rows = list(store_event_rows)
for ci, c in cities_df.iterrows():
    if T > 60 and rng.random() < INFRA_EVENT_PROB_PER_CITY:
        day = int(rng.integers(T // 2, T - 30))
        bonus = round(float(rng.uniform(*INFRA_FOOTFALL_BONUS)), 1)
        INFRA[S_CITY == ci, day:] += bonus
        store_events_rows.append(
            {
                "event_date": DATE_STR[day],
                "store_id": None,
                "city_id": int(c.city_id),
                "event_type": "metro_station" if c.is_metro else "new_mall_or_parking",
                "impact": bonus,
            }
        )

POP_RATIO = POP / POP[:, :1]
FT = np.minimum(
    100, S_BASE_TRAFFIC[:, None] * np.sqrt(POP_RATIO[S_CITY]) + INFRA
)  # (S,T)

GROWTH = np.zeros((S, N_CAT))  # differentiated store x category growth
for c, cat in enumerate(CATEGORIES):
    GROWTH[:, c] = rng.uniform(*CATEGORY_GROWTH_RANGE[cat], S)


# ============================================================
# 6. PRODUCTS (lifecycle, list prices)
# ============================================================
products = []
for cat in CATEGORIES:
    for brand in BRANDS[cat]:
        for i in range(3):
            launch = (
                -999
                if rng.random() >= PRODUCT_LAUNCH_LATE_PROB
                else int(rng.integers(int(T * 0.3), int(T * 0.9)))
            )
            disc = 10**9
            if rng.random() < PRODUCT_DISCONTINUE_PROB:
                # Discontinuation always falls after launch + ramp-up + minimum life
                lo = max(
                    max(launch, 0) + PRODUCT_RAMP_DAYS + PRODUCT_MIN_LIFE_DAYS,
                    int(T * 0.6),
                )
                hi = T - 30
                if lo < hi:
                    disc = int(rng.integers(lo, hi))
            lo_p, hi_p = PRODUCT_PRICE_RANGES[cat]
            products.append(
                {
                    "product_id": len(products) + 1,
                    "product_name": f"{brand} {cat} {i + 1}",
                    "brand_name": brand,
                    "cat_idx": CAT_IDX[cat],
                    "reference_price": float(rng.integers(lo_p, hi_p)),
                    "unit_cost": 0.0,
                    "base_demand": float(
                        rng.integers(*PRODUCT_BASE_DEMAND_RANGES[cat])
                    ),
                    "launch_idx": launch,
                    "discontinue_idx": disc,
                }
            )
products_df = pd.DataFrame(products)
products_df["brand_id"] = products_df.brand_name.map(BRAND_ID)
products_df["category_id"] = products_df.cat_idx + 1
products_df["unit_cost"] = [
    round(
        float(row.reference_price)
        * float(rng.uniform(*COST_RATIO_RANGE[CATEGORIES[int(row.cat_idx)]])),
        2,
    )
    for row in products_df.itertuples()
]
N_PROD = len(products_df)
PROD_CAT = products_df.cat_idx.values
PROD_BASE_PRICE = products_df.reference_price.values
PROD_BASE_DEMAND = products_df.base_demand.values
PROD_UNIT_COST = products_df.unit_cost.values
PROD_RETURN_RATE = np.array([RETURN_RATE[CATEGORIES[c]] for c in PROD_CAT])
LAUNCH = products_df.launch_idx.values
DISC = products_df.discontinue_idx.values.astype(np.int64)

ON_MARKET = (DAY[None, :] >= LAUNCH[:, None]) & (
    DAY[None, :] < DISC[:, None]
)  # (N_PROD,T)
LIFE = np.zeros((N_PROD, T))
for p in range(N_PROD):
    ramp = np.clip((DAY - LAUNCH[p]) / PRODUCT_RAMP_DAYS, 0, 1)
    dec = np.clip((DAY - (DISC[p] - PRODUCT_DECLINE_DAYS)) / PRODUCT_DECLINE_DAYS, 0, 1)
    LIFE[p] = ramp * (1 - PRODUCT_DECLINE_LOSS * dec) * ON_MARKET[p]

infl = np.array([ANNUAL_PRICE_INFLATION[c] for c in CATEGORIES])[PROD_CAT]
PRICE = np.round(
    PROD_BASE_PRICE[:, None] * (1 + infl[:, None]) ** YEARS_INT[None, :], 2
)  # (N_PROD,T)


# ============================================================
# 7. PROMOTIONS (priority-resolved: one campaign per store-category-day)
# ============================================================
PROMO_RANK = {p: i for i, p in enumerate(PROMO_PRIORITY)}
promo_rows = []
for s in range(S):
    for c in range(N_CAT):
        for _ in range(int(rng.integers(3, 9))):
            start = int(rng.integers(0, max(1, T - 30)))
            dur = int(rng.integers(3, 21))
            ptype = PROMO_PRIORITY[int(rng.integers(len(PROMO_PRIORITY)))]
            promo_rows.append(
                {
                    "promo_id": len(promo_rows),
                    "store_idx": s,
                    "cat_idx": c,
                    "promo_type": ptype,
                    "start_idx": start,
                    "end_idx": min(start + dur, T - 1),
                    "marketing_spend": int(rng.integers(5000, 100000)),
                    "priority_rank": PROMO_RANK[ptype],
                }
            )
promo_df = pd.DataFrame(promo_rows)

PROMO_SC = np.full((S, N_CAT, T), -1, dtype=np.int32)
# Lowest priority written first, so higher-priority campaigns overwrite overlapping days
for r in sorted(promo_rows, key=lambda r: -r["priority_rank"]):
    PROMO_SC[r["store_idx"], r["cat_idx"], r["start_idx"] : r["end_idx"] + 1] = r[
        "promo_id"
    ]
PROMO_EFF_DAYS = np.bincount(PROMO_SC[PROMO_SC >= 0], minlength=len(promo_df))

DISC_TAB = np.append(promo_df.promo_type.map(PROMO_DISCOUNT).values.astype(float), 0.0)
LIFT_TAB = np.append(
    promo_df.promo_type.map(PROMO_MARKETING_LIFT).values.astype(float), 1.0
)
SPEND_TAB = np.append(
    (
        promo_df.marketing_spend / (promo_df.end_idx - promo_df.start_idx + 1)
    ).values.astype(float),
    0.0,
)
TYPE_TAB = np.append(promo_df.promo_type.values.astype(object), "None")
DISC_SC = DISC_TAB[PROMO_SC]  # index -1 maps to the trailing "no promo" entry
LIFT_SC = LIFT_TAB[PROMO_SC]


# ============================================================
# 8. COMPETITORS (lifecycle, weighted presence, product-level price index)
# ============================================================
competitors = []
comp_types = list(COMPETITOR_TYPES)
for ci, c in cities_df.iterrows():
    for _ in range(int(rng.integers(*COMPETITORS_PER_CITY))):
        ctype = comp_types[int(rng.integers(len(comp_types)))]
        open_idx = (
            int(rng.integers(T // 4, T - 30))
            if rng.random() < COMPETITOR_ENTRY_PROB
            else -1
        )
        base_open = max(open_idx, 0)
        close_idx = T + 1
        if rng.random() < COMPETITOR_EXIT_PROB and base_open + 60 < T - 1:
            close_idx = int(rng.integers(base_open + 60, T - 1))
        competitors.append(
            {
                "competitor_id": len(competitors) + 1,
                "competitor_name": f"Competitor {len(competitors) + 1} ({ctype})",
                "competitor_type": ctype,
                "city_id": int(c.city_id),
                "city_idx": ci,
                "open_idx": open_idx,
                "close_idx": close_idx,
                "bias": float(rng.normal(0, 0.05)),
            }
        )
comp_df = pd.DataFrame(competitors)
K = len(comp_df)
COMP_CITY = comp_df.city_idx.values
COMP_OPEN = comp_df.open_idx.values
COMP_CLOSE = comp_df.close_idx.values
COMP_BIAS = comp_df.bias.values
COMP_OVERLAP = np.array(
    [[COMPETITOR_TYPES[t][cat] for cat in CATEGORIES] for t in comp_df.competitor_type]
)  # (K,C)
COMP_ACT = (
    (DAY[None, :] >= COMP_OPEN[:, None]) & (DAY[None, :] < COMP_CLOSE[:, None])
).astype(float)

# Category-level market shock on the log price multiplier (common to all of a competitor's products)
COMP_MULT = np.zeros((K, N_CAT, T))
x = np.zeros((K, N_CAT))
for t in range(T):
    x = (
        1 - COMPETITOR_MEAN_REVERSION
    ) * x + COMPETITOR_PRICE_VOLATILITY * rng.standard_normal((K, N_CAT))
    COMP_MULT[:, :, t] = np.exp(x)

# Product-level competitor reference: competitor price / our reference price, per product
COMP_PRODUCT_RATIO = np.exp(
    COMP_BIAS[:, None] + rng.normal(0, COMPETITOR_PRODUCT_NOISE, (K, N_PROD))
)

# Competitor price relative to OUR list price, per competitor and product and day.
# Competitors follow the same category list-price inflation as we do, so inflation cancels here.
CPR = COMP_PRODUCT_RATIO[:, :, None] * COMP_MULT[:, PROD_CAT, :]  # (K,N_PROD,T)

dist = rng.uniform(0.5, 8.0, size=(S, K))
PRES = (S_CITY[:, None] == COMP_CITY[None, :]) & (dist <= COMPETITOR_RADIUS_KM)  # (S,K)
# Effective weight: category overlap, scaled down with distance
W = (
    PRES[:, :, None]
    * COMP_OVERLAP[None, :, :]
    * np.clip(1 - dist / COMPETITOR_RADIUS_KM, 0, 1)[:, :, None]
)  # (S,K,C)
Wp = W[:, :, PROD_CAT]  # (S,K,N_PROD)

DEN_P = np.einsum("skp,kt->spt", Wp, COMP_ACT)  # effective weight
NUM_P = np.einsum("skp,kpt->spt", Wp, CPR * COMP_ACT[:, None, :], optimize=True)
# Weighted average competitor price relative to our list price; 1.0 when no competitor is present
COMP_IDX = np.where(DEN_P > 1e-9, NUM_P / np.maximum(DEN_P, 1e-9), 1.0)  # (S,N_PROD,T)
COUNT_PRESENT = np.einsum("sk,kt->st", PRES.astype(float), COMP_ACT)  # unweighted count


# ============================================================
# 9. STORE-PRODUCT ASSORTMENT (filtered to pairs that actually trade)
# ============================================================
ps_list, pp_list, pend_list = [], [], []
for s in range(S):
    for p in range(N_PROD):
        if rng.random() < ASSORTMENT_AVAILABILITY_PROB:
            ps_list.append(s)
            pp_list.append(p)
            pend_list.append(
                int(rng.integers(T // 3, T)) if rng.random() < DELIST_PROB else T + 1
            )

PS = np.array(ps_list, dtype=int)
PP = np.array(pp_list, dtype=int)
PEND = np.array(pend_list, dtype=int)

# Remove pairs that never become active (delisted before the store opens or the product launches)
ACTIVE = OPEN[PS] & ON_MARKET[PP] & (DAY[None, :] < PEND[:, None])
keep = ACTIVE.any(axis=1)
PS, PP, PEND, ACTIVE = PS[keep], PP[keep], PEND[keep], ACTIVE[keep]
P = len(PS)

FIRST = ACTIVE.argmax(axis=1)  # first active day
# First inactive day: earliest of delisting, store closure, product discontinuation, horizon
END_IDX = np.minimum(np.minimum(PEND, S_CLOSE[PS]), np.minimum(DISC[PP], T))
EXPECTED = (DAY[None, :] >= FIRST[:, None]) & (DAY[None, :] < END_IDX[:, None])
if not np.array_equal(ACTIVE, EXPECTED):
    raise RuntimeError(
        "Assortment activity is not one contiguous interval; check lifecycle inputs."
    )

PCAT = PROD_CAT[PP]
PCITY = S_CITY[PS]
PREG = S_REG[PS]
PBASE = PROD_BASE_DEMAND[PP]
PREF = PROD_BASE_PRICE[PP]  # reference price used to calibrate PBASE
MALL_F = np.where(S_MALL[PS] == 1, 1.2, 1.0)
PARK_F = np.where((PCAT == 0) & (S_PARK[PS] == 1), 1.1, 1.0)


# ============================================================
# 10. SUPPLIERS & LEAD TIMES
# ============================================================
sup_rows = []
for b in brands_df.itertuples():
    rel, extra = BRAND_SUPPLIER_PROFILE[b.brand_name]
    sup_rows.append(
        {
            "supplier_id": len(sup_rows) + 1,
            "supplier_name": f"{b.brand_name} Supply Co",
            "brand_id": int(b.brand_id),
            "reliability": rel,
            "extra_lead_days": extra,
        }
    )
suppliers_df = pd.DataFrame(sup_rows)
N_SUP = len(suppliers_df)
SUP_REL = suppliers_df.reliability.values
SUP_EXTRA = suppliers_df.extra_lead_days.values.astype(int)
SUP_OF_BRAND = dict(
    zip(suppliers_df.brand_id, suppliers_df.supplier_id - 1)
)  # zero-based
PROD_SUP = products_df.brand_id.map(SUP_OF_BRAND).values.astype(int)
DISR = rng.random((N_SUP, T)) < SUPPLIER_DISRUPTION_DAILY_PROB

PSUP = PROD_SUP[PP]
LT = S_LEAD[PS] + SUP_EXTRA[PSUP]  # baseline lead time (days)


# ============================================================
# 11. DAILY SIMULATION: sequential inventory, demand, replenishment
# ============================================================
# Per-step order of operations:
#   1 deactivation (write off stock, cancel pending)
#   2 initial stock load on first active day
#   3 receipts (active pairs only)
#   4 demand
#   5 fulfilment
#   6 reorder decision
#   7 write sales and inventory rows
# Opening + received - sold - adjustment = closing holds for every row.

on_hand = np.zeros(P)  # stock starts at zero; loaded on first activation
pending_qty = np.zeros(P)
pending_arr = np.full(P, -1)
pending_row = np.full(P, -1)
ema = PBASE.copy()
INIT_STOCK = np.round(PBASE * INITIAL_STOCK_DAYS)
orders = []
DEM = np.full((T, P), np.nan)
sales_seq = 0
prev_act = np.zeros(P, dtype=bool)

init_csv(SALES_PATH, SALES_COLS)
init_csv(INV_PATH, INV_COLS)
if EXPORT_SIMULATOR_TRUTH:
    init_csv(TRUTH_PATH, TRUTH_COLS)
else:
    # Avoid leaving a stale truth file from an earlier run when export is disabled.
    if os.path.exists(TRUTH_PATH):
        os.remove(TRUTH_PATH)
# This generator intentionally does not create engineered ML feature exports.
legacy_feature_path = f"{OUT}/demand_features.csv"
if os.path.exists(legacy_feature_path):
    os.remove(legacy_feature_path)

print("⏳ Running daily simulation...")
for t in range(T):
    act = ACTIVE[:, t]
    opening = on_hand.copy()
    received = np.zeros(P)
    adj = np.zeros(P)

    # 1. Deactivation: write off stock and cancel pending deliveries before any receipts
    deact = np.where(prev_act & ~act)[0]
    if deact.size:
        adj[deact] = on_hand[deact]
        on_hand[deact] = 0.0
        for p in deact:
            if pending_row[p] >= 0:
                orders[pending_row[p]]["order_status"] = "cancelled"
        pending_qty[deact] = 0.0
        pending_arr[deact] = -1
        pending_row[deact] = -1
    prev_act = act.copy()

    # 2. Initial stock load on the first active day
    for p in np.where(FIRST == t)[0]:
        q = INIT_STOCK[p]
        on_hand[p] += q
        received[p] += q
        orders.append(
            {
                "order_id": len(orders) + 1,
                "order_type": "initial_load",
                "store_id": int(PS[p]) + 1,
                "product_id": int(PP[p]) + 1,
                "supplier_id": int(PSUP[p]) + 1,
                "order_date": DATE_STR[t],
                "expected_arrival": DATE_STR[t],
                "order_qty": int(q),
                "actual_arrival": DATE_STR[t],
                "received_qty": int(q),
                "order_status": "received",
            }
        )

    # 3. Receipts for active pairs
    for p in np.where((pending_arr == t) & (pending_qty > 0) & act)[0]:
        q = pending_qty[p]
        on_hand[p] += q
        received[p] += q
        o = orders[pending_row[p]]
        o["actual_arrival"] = DATE_STR[t]
        o["received_qty"] = int(q)
        o["order_status"] = "received"
        pending_qty[p] = 0.0
        pending_arr[p] = -1
        pending_row[p] = -1

    # 4. Demand
    disc = DISC_SC[PS, PCAT, t]
    eff = 1.0 - disc
    own_ratio = PRICE[PP, t] * eff / PREF  # list price x discount vs reference
    comp_idx = np.clip(COMP_IDX[PS, PP, t], 0.75, 1.25)  # relative to our list price
    pressure = DEN_P[PS, PP, t]
    lam = (
        PBASE
        * (1 + GROWTH[PS, PCAT]) ** YEARS_FRAC[t]
        * LIFE[PP, t]
        * FEST_BOOST[PREG, PCAT, t]
        * SEASON[PCAT, MONTH[t]]
        * (WEEKEND_BOOST[PCAT] if IS_WEEKEND[t] else 1.0)
        * (SALARY_ARR[PCAT] if SALARY_DAY[t] else 1.0)
        * WM[PCAT, PCITY, t]
        * (0.8 + FT[PS, t] / 100 * 0.5)
        * (0.7 + POP[PCITY, t] / 20000 * 0.6)
        * MALL_F
        * PARK_F
        * LIFT_SC[PS, PCAT, t]
        * own_ratio ** ELAST[PCAT]
        * comp_idx**COMP_CROSS_ELASTICITY
        * np.maximum(0.6, 1 - pressure * COMP_COUNT_PENALTY)
        * rng.lognormal(0, 0.1, P)
    )
    demand = np.where(act, rng.poisson(np.maximum(lam, 0.0)), 0).astype(float)
    DEM[t] = np.where(act, demand, np.nan)

    # 5. Fulfilment
    sold = np.minimum(demand, on_hand).astype(int)
    lost = demand - sold
    # Returns are observable business events. Same-day returns are resalable and
    # returned to sellable inventory after the day's gross sales are fulfilled.
    returns_qty = rng.binomial(sold, PROD_RETURN_RATE[PP]).astype(int)
    on_hand = on_hand - sold + returns_qty
    net_sold = sold - returns_qty
    ema = np.where(act, (1 - DEMAND_EMA_ALPHA) * ema + DEMAND_EMA_ALPHA * sold, ema)
    closing = on_hand.copy()

    # 6. Dynamic reorder point and order-up-to level
    safety = SERVICE_Z * DEMAND_CV * ema * np.sqrt(LT)
    rop = ema * LT + safety
    out_to = ema * (LT + REVIEW_PERIOD_DAYS) + safety
    position = on_hand + pending_qty
    for p in np.where(act & (pending_qty == 0) & (position <= rop))[0]:
        qty = int(np.ceil(out_to[p] - position[p]))
        if qty <= 0:
            continue
        sup = int(PSUP[p])
        late = rng.random() > SUP_REL[sup]
        delay = int(rng.integers(1, 4)) if late else 0
        if DISR[sup, t]:
            delay += int(rng.integers(*DISRUPTION_EXTRA_DAYS))
        exp_idx = t + int(LT[p])
        arrival = exp_idx + delay
        orders.append(
            {
                "order_id": len(orders) + 1,
                "order_type": "replenishment",
                "store_id": int(PS[p]) + 1,
                "product_id": int(PP[p]) + 1,
                "supplier_id": sup + 1,
                "order_date": DATE_STR[t],
                "expected_arrival": dstr(exp_idx),
                "order_qty": qty,
                "actual_arrival": None,
                "received_qty": 0,
                "order_status": "open",
            }
        )
        pending_qty[p] = qty
        pending_arr[p] = arrival
        pending_row[p] = len(orders) - 1

    # 7. Write daily sales and inventory
    if act.any():
        m = act
        n = int(m.sum())
        pid = PROMO_SC[PS[m], PCAT[m], t]
        pr = PRICE[PP[m], t]
        fp = np.round(pr * eff[m], 2)
        sales_df = pd.DataFrame(
            {
                "sales_id": np.arange(sales_seq + 1, sales_seq + n + 1),
                "date": DATE_STR[t],
                "store_id": PS[m] + 1,
                "product_id": PP[m] + 1,
                "promo_id": pd.Series(pid).where(pid >= 0).astype("Int64").array,
                "promo_type": TYPE_TAB[pid],
                "list_price": pr,
                "discount_pct": np.round(disc[m] * 100, 1),
                "final_price": fp,
                "sales_qty": sold[m].astype(int),
                "returns_qty": returns_qty[m].astype(int),
                "net_sales_qty": net_sold[m].astype(int),
                "unit_cost": np.round(PROD_UNIT_COST[PP[m]], 2),
                "cogs": np.round(net_sold[m] * PROD_UNIT_COST[PP[m]], 2),
                "sales_revenue": np.round(net_sold[m] * fp, 2),
                "gross_profit": np.round(net_sold[m] * (fp - PROD_UNIT_COST[PP[m]]), 2),
                "gross_margin_pct": np.where(
                    net_sold[m] > 0,
                    np.round(
                        (fp - PROD_UNIT_COST[PP[m]]) / np.maximum(fp, 0.01) * 100, 2
                    ),
                    0.0,
                ),
                "competitor_price_index": np.round(COMP_IDX[PS[m], PP[m], t], 4),
                "local_competitor_count": COUNT_PRESENT[PS[m], t].astype(int),
            }
        )
        sales_seq += n
        append_rows(sales_df, SALES_PATH, SALES_COLS)

    im = act | (adj > 0)
    if im.any():
        inv_df = pd.DataFrame(
            {
                "date": DATE_STR[t],
                "store_id": PS[im] + 1,
                "product_id": PP[im] + 1,
                "opening_inventory": opening[im].astype(int),
                "received_qty": received[im].astype(int),
                "returned_qty": returns_qty[im].astype(int),
                "sold_qty": sold[im].astype(int),
                "adjustment_qty": adj[im].astype(int),
                "closing_inventory": closing[im].astype(int),
                "on_order_qty": pending_qty[im].astype(int),
                "reorder_point": np.round(np.where(act, rop, 0.0)[im], 1),
                "safety_stock": np.round(np.where(act, safety, 0.0)[im], 1),
                "out_of_stock_at_close_flag": (closing[im] <= 0).astype(int),
            }
        )
        append_rows(inv_df, INV_PATH, INV_COLS)

    if EXPORT_SIMULATOR_TRUTH and act.any():
        truth_df = pd.DataFrame(
            {
                "date": DATE_STR[t],
                "store_id": PS[act] + 1,
                "product_id": PP[act] + 1,
                "true_demand": demand[act].astype(int),
                "lost_sales": lost[act].astype(int),
            }
        )
        append_rows(truth_df, TRUTH_PATH, TRUTH_COLS)

print(f"✅ Simulation complete: {sales_seq} sales rows, {len(orders)} orders")
print(f"   Period: {dates.min().date()} to {dates.max().date()} ({T:,} days)")
print(
    f"   Simulator truth export: {'enabled' if EXPORT_SIMULATOR_TRUTH else 'disabled'}"
)


# ============================================================
# 12. STORE-DAY CUSTOMER FEATURES (simulated behavioural features, not transaction records)
# ============================================================
seg_foot = np.array([SEGMENT_PROFILES[a]["footfall_mult"] for a in SI.area_type.values])
seg_items = np.array(
    [SEGMENT_PROFILES[a]["items_per_txn"] for a in SI.area_type.values]
)
seg_repeat = np.array(
    [SEGMENT_PROFILES[a]["repeat_ratio"] for a in SI.area_type.values]
)
seg_online = np.array(
    [SEGMENT_PROFILES[a]["online_ratio"] for a in SI.area_type.values]
)

noise = rng.normal(1, 0.08, (S, T))
prem_f = 1 + 0.2 * PREM_T
footfall = np.round(
    CUSTOMER_FOOTFALL_BASE
    * seg_foot[:, None]
    * prem_f
    * (FT / 50)
    * np.where(IS_WEEKEND, 1.25, 1.0)[None, :]
    * noise
).astype(int)
conv = np.clip(
    CUSTOMER_BASE_CONVERSION * prem_f * (1 + rng.normal(0, 0.03, (S, T))), 0.05, 0.6
)
repeat = np.clip(seg_repeat[:, None] + 0.02 * YEARS_FRAC[None, :], 0, 0.9)
loyalty = np.clip(0.8 * repeat + rng.normal(0, 0.02, (S, T)), 0, 1)
online = np.clip(
    seg_online[:, None] + 0.05 * S_PICKUP[:, None] + 0.01 * YEARS_FRAC[None, :], 0, 0.6
)
income = np.round(GDP[S_CITY] / 100000, 2)  # (S,T)
items = np.round(seg_items[:, None] * (1 + 0.1 * PREM_T) * noise, 2)
age = np.round(
    (DAY[None, :] - S_OPEN_OFF[:, None]) / 365.25, 2
)  # from real opening date

si, ti = np.nonzero(OPEN)
store_daily = pd.DataFrame(
    {
        "date": DATE_STR[ti],
        "store_id": si + 1,
        "store_age_years": age[si, ti],
        "store_size_sqft": SIZE_T[si, ti],
        "premium_store_flag": PREM_T[si, ti],
        "traffic_index": np.round(FT[si, ti], 1),
        "customer_footfall": footfall[si, ti],
        "conversion_rate": np.round(conv[si, ti], 4),
        "estimated_transactions": np.round(footfall[si, ti] * conv[si, ti]).astype(int),
        "estimated_average_items_per_transaction": items[si, ti],
        "repeat_customer_ratio": np.round(repeat[si, ti], 4),
        "customer_loyalty_index": np.round(loyalty[si, ti], 4),
        "customer_income_index": income[si, ti],
        "customer_age_group": S_AGE_GROUP[si],
        "online_order_ratio": np.round(online[si, ti], 4),
    }
)
write_csv(store_daily, "store_daily.csv")


# ============================================================
# 14. MASTER, RELATIONSHIP & REFERENCE TABLES
# ============================================================
write_csv(countries_df, "countries.csv")
write_csv(regions_df, "regions.csv")
write_csv(
    cities_df[
        [
            "city_id",
            "city_name",
            "region_id",
            "mall_count",
            "is_metro",
            "pop_growth_rate",
        ]
    ],
    "cities.csv",
)
write_csv(dim_date, "dim_date.csv")
write_csv(categories_df, "categories.csv")
write_csv(brands_df, "brands.csv")

city_yearly = []
for ci, c in cities_df.iterrows():
    for t in JAN1:
        city_yearly.append(
            {
                "city_id": int(c.city_id),
                "year": int(dates[t].year),
                "population_density": round(float(POP[ci, t]), 1),
                "gdp_per_capita": round(float(GDP[ci, t]), 0),
            }
        )
write_csv(
    frame(city_yearly, ["city_id", "year", "population_density", "gdp_per_capita"]),
    "city_yearly.csv",
)

write_csv(
    pd.DataFrame(
        {
            "city_id": np.repeat(cities_df.city_id.values, T),
            "date": np.tile(DATE_STR, N_CITY),
            "temperature_c": TEMP.ravel(),
            "rainfall_mm": RAIN.ravel(),
            "humidity_pct": HUM.ravel(),
            "weather_condition": COND.ravel(),
        }
    ),
    "weather_daily.csv",
)

rh = np.argwhere(IS_HOLIDAY == 1)
write_csv(
    pd.DataFrame(
        {
            "region_id": rh[:, 0] + 1,
            "date": DATE_STR[rh[:, 1]],
            "holiday_name": FEST_NAME[rh[:, 0], rh[:, 1]],
            "festival_intensity": FEST_INTENSITY[rh[:, 0], rh[:, 1]],
        }
    ),
    "regional_holidays.csv",
)

write_csv(
    SI[
        [
            "store_id",
            "store_name",
            "store_code",
            "city_id",
            "opening_date",
            "closing_date",
        ]
    ],
    "stores.csv",
)
write_csv(frame(store_attr_rows, ATTR_COLS), "store_attributes_history.csv")
write_csv(frame(store_events_rows, EVENT_COLS), "store_events.csv")

write_csv(
    products_df.assign(
        launch_date=[DATE_STR[max(int(l), 0)] for l in LAUNCH],
        discontinuation_date=[dstr(d) for d in DISC],
        is_active=(DISC >= T).astype(int),
    )[
        [
            "product_id",
            "product_name",
            "brand_id",
            "category_id",
            "reference_price",
            "unit_cost",
            "launch_date",
            "discontinuation_date",
            "is_active",
        ]
    ],
    "products.csv",
)

write_csv(
    frame(
        [
            {"product_id": p + 1, "year": int(dates[t].year), "list_price": PRICE[p, t]}
            for p in range(N_PROD)
            for t in JAN1
        ],
        ["product_id", "year", "list_price"],
    ),
    "product_price_history.csv",
)

write_csv(suppliers_df, "suppliers.csv")

# Assortment record: effective period is the trading window of the pair
asr_from = [DATE_STR[f] for f in FIRST]
asr_to = [dstr(e) for e in END_IDX]
write_csv(
    pd.DataFrame(
        {
            "assortment_id": np.arange(1, P + 1),
            "store_id": PS + 1,
            "product_id": PP + 1,
            "effective_from": asr_from,
            "effective_to": asr_to,
            "is_available": (END_IDX >= T).astype(int),
        }
    ),
    "store_product_assortment.csv",
)

write_csv(
    pd.DataFrame(
        {
            "store_id": PS + 1,
            "product_id": PP + 1,
            "supplier_id": PSUP + 1,
            "lead_time_days": LT,
            "effective_from": asr_from,
            "effective_to": asr_to,
        }
    ),
    "store_product_supplier.csv",
)

write_csv(
    pd.DataFrame(
        {
            "policy_id": np.arange(1, P + 1),
            "store_id": PS + 1,
            "product_id": PP + 1,
            "service_level_z": SERVICE_Z,
            "review_period_days": REVIEW_PERIOD_DAYS,
            "demand_cv": DEMAND_CV,
            "demand_ema_alpha": DEMAND_EMA_ALPHA,
            "initial_stock_days": INITIAL_STOCK_DAYS,
            "effective_from": asr_from,
            "effective_to": asr_to,
        }
    ),
    "inventory_policies.csv",
)

write_csv(
    pd.DataFrame(
        {
            "promo_id": promo_df.promo_id.values,
            "promo_type": promo_df.promo_type.values,
            "start_date": DATE_STR[promo_df.start_idx.values],
            "end_date": DATE_STR[promo_df.end_idx.values],
            "discount_pct": [
                round(PROMO_DISCOUNT[x] * 100, 1) for x in promo_df.promo_type
            ],
            "marketing_spend": promo_df.marketing_spend.values,
            "priority_rank": promo_df.priority_rank.values,
            "effective_days": PROMO_EFF_DAYS,
        }
    ),
    "promotions.csv",
)

write_csv(
    pd.DataFrame(
        {
            "promo_id": promo_df.promo_id.values,
            "store_id": promo_df.store_idx.values + 1,
            "category_id": promo_df.cat_idx.values + 1,
        }
    ),
    "promotion_targets.csv",
)

write_csv(
    pd.DataFrame(
        {
            "competitor_id": comp_df.competitor_id.values,
            "competitor_name": comp_df.competitor_name.values,
            "competitor_type": comp_df.competitor_type.values,
            "city_id": comp_df.city_id.values,
            # Competitors open before the window are left-censored: they start on the first day
            "open_date": [DATE_STR[max(int(i), 0)] for i in COMP_OPEN],
            "close_date": [dstr(i) for i in COMP_CLOSE],
        }
    ),
    "competitors.csv",
)

pres_idx = np.argwhere(PRES)
si_, ki_ = pres_idx[:, 0], pres_idx[:, 1]
pe_from = np.maximum(np.maximum(S_OPEN[si_], COMP_OPEN[ki_]), 0)
pe_to = np.minimum(S_CLOSE[si_], COMP_CLOSE[ki_])
keep_cp = (pe_from < pe_to) & (pe_from < T)
si_k, ki_k = si_[keep_cp], ki_[keep_cp]
write_csv(
    pd.DataFrame(
        {
            "competitor_presence_id": np.arange(1, keep_cp.sum() + 1),
            "store_id": si_k + 1,
            "competitor_id": ki_k + 1,
            "distance_km": np.round(dist[si_k, ki_k], 2),
            "overlap_electronics": COMP_OVERLAP[ki_k, 0],
            "overlap_clothing": COMP_OVERLAP[ki_k, 1],
            "overlap_grocery": COMP_OVERLAP[ki_k, 2],
            "effective_from": [DATE_STR[i] for i in pe_from[keep_cp]],
            "effective_to": [dstr(i) for i in pe_to[keep_cp]],
        }
    ),
    "competitor_presence.csv",
)

write_csv(frame(orders, ORDER_COLS), "replenishment.csv")

print(
    f"✅ Stores: {S} | Products: {N_PROD} | Store-product pairs: {P} | Competitors: {K}"
)
print(f"✅ Promotions: {len(promo_df)} | Purchase orders: {len(orders)}")


# ============================================================
# 15. VALIDATION
# ============================================================
DATE_COLS = {
    "date",
    "full_date",
    "effective_from",
    "effective_to",
    "opening_date",
    "closing_date",
    "launch_date",
    "discontinuation_date",
    "open_date",
    "close_date",
    "event_date",
    "start_date",
    "end_date",
    "order_date",
    "expected_arrival",
    "actual_arrival",
}


def load(name):
    df = pd.read_csv(f"{OUT}/{name}")
    for c in DATE_COLS & set(df.columns):
        df[c] = pd.to_datetime(df[c])
    return df


def validate():
    errs = []

    def chk(cond, msg):
        if not bool(np.all(cond)):
            errs.append(msg)

    F = {
        n: load(n)
        for n in [
            "countries.csv",
            "regions.csv",
            "cities.csv",
            "categories.csv",
            "brands.csv",
            "dim_date.csv",
            "products.csv",
            "suppliers.csv",
            "stores.csv",
            "store_attributes_history.csv",
            "store_events.csv",
            "store_product_assortment.csv",
            "store_product_supplier.csv",
            "inventory_policies.csv",
            "promotions.csv",
            "promotion_targets.csv",
            "competitors.csv",
            "competitor_presence.csv",
            "city_yearly.csv",
            "product_price_history.csv",
            "weather_daily.csv",
            "regional_holidays.csv",
            "store_daily.csv",
            "replenishment.csv",
            "sales_data.csv",
            "inventory_daily.csv",
        ]
    }
    if EXPORT_SIMULATOR_TRUTH:
        F["sim_truth_daily.csv"] = load("sim_truth_daily.csv")
    sales = F["sales_data.csv"]
    inv = F["inventory_daily.csv"]
    rp = F["replenishment.csv"]
    st = F["stores.csv"]
    pr = F["products.csv"]
    asr = F["store_product_assortment.csv"]

    # ---- 1. Primary keys ---------------------------------------
    PKS = {
        "countries.csv": ["country_id"],
        "regions.csv": ["region_id"],
        "cities.csv": ["city_id"],
        "categories.csv": ["category_id"],
        "brands.csv": ["brand_id"],
        "dim_date.csv": ["date_id"],
        "products.csv": ["product_id"],
        "suppliers.csv": ["supplier_id"],
        "stores.csv": ["store_id"],
        "store_attributes_history.csv": ["store_attribute_id"],
        "store_product_assortment.csv": ["assortment_id"],
        "store_product_supplier.csv": ["store_id", "product_id"],
        "inventory_policies.csv": ["policy_id"],
        "promotions.csv": ["promo_id"],
        "promotion_targets.csv": ["promo_id", "store_id", "category_id"],
        "competitors.csv": ["competitor_id"],
        "competitor_presence.csv": ["competitor_presence_id"],
        "city_yearly.csv": ["city_id", "year"],
        "product_price_history.csv": ["product_id", "year"],
        "weather_daily.csv": ["city_id", "date"],
        "regional_holidays.csv": ["region_id", "date"],
        "store_daily.csv": ["store_id", "date"],
        "replenishment.csv": ["order_id"],
        "sales_data.csv": ["sales_id"],
        "inventory_daily.csv": ["store_id", "product_id", "date"],
    }
    for name, keys in PKS.items():
        chk(~F[name].duplicated(keys).any(), f"primary key not unique: {name} {keys}")
    chk(
        ~sales.duplicated(["date", "store_id", "product_id"]).any(),
        "duplicate sales grain",
    )

    # ---- 2. Foreign keys ---------------------------------------
    FKS = [
        ("regions.csv", "country_id", "countries.csv", "country_id"),
        ("cities.csv", "region_id", "regions.csv", "region_id"),
        ("brands.csv", "category_id", "categories.csv", "category_id"),
        ("products.csv", "brand_id", "brands.csv", "brand_id"),
        ("products.csv", "category_id", "categories.csv", "category_id"),
        ("suppliers.csv", "brand_id", "brands.csv", "brand_id"),
        ("stores.csv", "city_id", "cities.csv", "city_id"),
        ("store_attributes_history.csv", "store_id", "stores.csv", "store_id"),
        ("store_events.csv", "store_id", "stores.csv", "store_id"),
        ("store_events.csv", "city_id", "cities.csv", "city_id"),
        ("store_product_assortment.csv", "store_id", "stores.csv", "store_id"),
        ("store_product_assortment.csv", "product_id", "products.csv", "product_id"),
        ("store_product_supplier.csv", "store_id", "stores.csv", "store_id"),
        ("store_product_supplier.csv", "product_id", "products.csv", "product_id"),
        ("store_product_supplier.csv", "supplier_id", "suppliers.csv", "supplier_id"),
        ("inventory_policies.csv", "store_id", "stores.csv", "store_id"),
        ("inventory_policies.csv", "product_id", "products.csv", "product_id"),
        ("promotion_targets.csv", "promo_id", "promotions.csv", "promo_id"),
        ("promotion_targets.csv", "store_id", "stores.csv", "store_id"),
        ("promotion_targets.csv", "category_id", "categories.csv", "category_id"),
        ("competitors.csv", "city_id", "cities.csv", "city_id"),
        ("competitor_presence.csv", "store_id", "stores.csv", "store_id"),
        (
            "competitor_presence.csv",
            "competitor_id",
            "competitors.csv",
            "competitor_id",
        ),
        ("product_price_history.csv", "product_id", "products.csv", "product_id"),
        ("city_yearly.csv", "city_id", "cities.csv", "city_id"),
        ("weather_daily.csv", "city_id", "cities.csv", "city_id"),
        ("regional_holidays.csv", "region_id", "regions.csv", "region_id"),
        ("store_daily.csv", "store_id", "stores.csv", "store_id"),
        ("replenishment.csv", "store_id", "stores.csv", "store_id"),
        ("replenishment.csv", "product_id", "products.csv", "product_id"),
        ("replenishment.csv", "supplier_id", "suppliers.csv", "supplier_id"),
        ("sales_data.csv", "store_id", "stores.csv", "store_id"),
        ("sales_data.csv", "product_id", "products.csv", "product_id"),
        ("sales_data.csv", "promo_id", "promotions.csv", "promo_id"),
        ("inventory_daily.csv", "store_id", "stores.csv", "store_id"),
        ("inventory_daily.csv", "product_id", "products.csv", "product_id"),
    ]
    for child, col, parent, pcol in FKS:
        vals = F[child][col].dropna()
        chk(vals.isin(F[parent][pcol]).all(), f"FK {child}.{col} -> {parent}.{pcol}")

    dim_dates = F["dim_date.csv"].full_date
    chk(sales.date.isin(dim_dates).all(), "sales dates missing from dim_date")
    chk(inv.date.isin(dim_dates).all(), "inventory dates missing from dim_date")

    # ---- 3. Store lifecycle --------------------------------------
    chk(
        st.closing_date.isna() | (st.closing_date > st.opening_date),
        "store closes on or before opening",
    )
    chk(
        sales.merge(
            st[["store_id", "opening_date", "closing_date"]], on="store_id", how="left"
        )
        .pipe(
            lambda m: (
                (m.date >= m.opening_date)
                & (m.closing_date.isna() | (m.date < m.closing_date))
            )
        )
        .all(),
        "sales outside store lifetime",
    )

    ev = F["store_events.csv"].dropna(subset=["store_id"]).copy()
    ev["store_id"] = ev.store_id.astype(int)
    ev = ev.merge(
        st[["store_id", "opening_date", "closing_date"]], on="store_id", how="left"
    )
    chk(
        (ev.event_date >= ev.opening_date)
        & (ev.closing_date.isna() | (ev.event_date < ev.closing_date)),
        "store event outside store lifetime",
    )

    # ---- 4. Product lifecycle ------------------------------------
    chk(
        pr.discontinuation_date.isna() | (pr.discontinuation_date > pr.launch_date),
        "product discontinued on or before launch",
    )
    chk(
        sales.merge(
            pr[["product_id", "launch_date", "discontinuation_date"]],
            on="product_id",
            how="left",
        )
        .pipe(
            lambda m: (
                (m.date >= m.launch_date)
                & (m.discontinuation_date.isna() | (m.date < m.discontinuation_date))
            )
        )
        .all(),
        "sales outside product lifetime",
    )

    # ---- 5. Assortment lifecycle ---------------------------------
    chk(asr.effective_from.notna().all(), "assortment without effective_from")
    chk(
        asr.effective_to.isna() | (asr.effective_to > asr.effective_from),
        "assortment period invalid",
    )
    am = asr.merge(
        st[["store_id", "opening_date", "closing_date"]], on="store_id", how="left"
    ).merge(
        pr[["product_id", "launch_date", "discontinuation_date"]],
        on="product_id",
        how="left",
    )
    chk(am.effective_from >= am.opening_date, "assortment starts before store opens")
    chk(am.effective_from >= am.launch_date, "assortment starts before product launch")
    chk(
        am.effective_to.isna()
        | am.closing_date.isna()
        | (am.effective_to <= am.closing_date),
        "assortment ends after store closure",
    )
    chk(
        am.effective_to.isna()
        | am.discontinuation_date.isna()
        | (am.effective_to <= am.discontinuation_date),
        "assortment ends after product discontinuation",
    )
    chk(
        asr.effective_to.isna() == (asr.is_available == 1),
        "is_available inconsistent with effective_to",
    )
    chk(
        F["store_product_supplier.csv"]
        .merge(
            asr[["store_id", "product_id", "effective_from"]],
            on=["store_id", "product_id"],
            how="left",
            suffixes=("", "_asr"),
        )
        .effective_from_asr.notna()
        .all(),
        "supplier mapping without assortment record",
    )

    # Every sale and inventory row sits inside its pair's assortment period
    sm = sales[["date", "store_id", "product_id"]].merge(
        asr[["store_id", "product_id", "effective_from", "effective_to"]],
        on=["store_id", "product_id"],
        how="left",
    )
    chk(sm.effective_from.notna().all(), "sales for a pair with no assortment record")
    chk(
        (sm.date >= sm.effective_from)
        & (sm.effective_to.isna() | (sm.date < sm.effective_to)),
        "sales outside assortment period",
    )
    im_ = inv[["date", "store_id", "product_id"]].merge(
        asr[["store_id", "product_id", "effective_from", "effective_to"]],
        on=["store_id", "product_id"],
        how="left",
    )
    chk(
        im_.effective_from.notna().all(),
        "inventory for a pair with no assortment record",
    )
    chk(
        (im_.date >= im_.effective_from)
        & (im_.effective_to.isna() | (im_.date <= im_.effective_to)),
        "inventory outside assortment period (deactivation day may equal effective_to)",
    )

    # ---- 6. Store attribute history -----------------------------
    ah = (
        F["store_attributes_history.csv"]
        .sort_values(["store_id", "effective_from"])
        .copy()
    )
    chk(
        ah.effective_to.isna() | (ah.effective_to > ah.effective_from),
        "attribute period invalid",
    )
    ah["next_from"] = ah.groupby("store_id").effective_from.shift(-1)
    overlap = (
        ah.effective_to.notna()
        & ah.next_from.notna()
        & (ah.effective_to > ah.next_from)
    )
    chk(~overlap.any(), "overlapping store attribute periods")
    chk(ah.groupby("store_id").size().gt(0).all(), "store without attribute history")

    # ---- 7. Competitor presence ---------------------------------
    cp = (
        F["competitor_presence.csv"]
        .merge(
            F["competitors.csv"][
                ["competitor_id", "city_id", "open_date", "close_date"]
            ].rename(columns={"city_id": "comp_city_id"}),
            on="competitor_id",
            how="left",
        )
        .merge(
            st[["store_id", "city_id", "opening_date", "closing_date"]].rename(
                columns={"city_id": "store_city_id"}
            ),
            on="store_id",
            how="left",
        )
    )
    chk(
        cp.effective_to.isna() | (cp.effective_to > cp.effective_from),
        "competitor presence period invalid",
    )
    chk(cp.effective_from >= cp.open_date, "presence starts before competitor opens")
    chk(cp.effective_from >= cp.opening_date, "presence starts before store opens")
    chk(
        cp.effective_to.isna()
        | cp.close_date.isna()
        | (cp.effective_to <= cp.close_date),
        "presence outlasts competitor",
    )
    chk(
        cp.effective_to.isna()
        | cp.closing_date.isna()
        | (cp.effective_to <= cp.closing_date),
        "presence outlasts store",
    )
    chk(cp.store_city_id == cp.comp_city_id, "competitor presence across cities")

    # ---- 8. Observed sales identities ---------------------------
    crit = [
        "date",
        "store_id",
        "product_id",
        "sales_qty",
        "returns_qty",
        "net_sales_qty",
        "final_price",
        "unit_cost",
        "sales_revenue",
    ]
    chk(
        sales[crit].notna().all().all(),
        "missing values in critical observed sales columns",
    )
    chk(
        (sales.sales_qty >= 0)
        & (sales.returns_qty >= 0)
        & (sales.returns_qty <= sales.sales_qty),
        "invalid sales or return quantity",
    )
    chk(
        sales.net_sales_qty == sales.sales_qty - sales.returns_qty,
        "net_sales_qty != sales_qty - returns_qty",
    )
    tol = 0.01 * sales.net_sales_qty + 0.01
    chk(
        (sales.sales_revenue - sales.net_sales_qty * sales.final_price).abs() <= tol,
        "sales_revenue inconsistent with net_sales_qty x final_price",
    )
    chk(
        (sales.cogs - sales.net_sales_qty * sales.unit_cost).abs() <= tol,
        "COGS inconsistent with net_sales_qty x unit_cost",
    )
    chk(
        (sales.gross_profit - (sales.sales_revenue - sales.cogs)).abs() <= tol,
        "gross_profit inconsistent with revenue less COGS",
    )
    chk(sales.final_price <= sales.list_price + 0.005, "final price above list price")
    chk(
        not (
            {"demand", "true_demand", "lost_sales", "marketing_spend_daily"}
            & set(sales.columns)
        ),
        "latent outcomes or duplicated campaign spend leaked into sales_data.csv",
    )

    # ---- 9. Inventory reconciliation and continuity -------------
    recon = (
        inv.opening_inventory
        + inv.received_qty
        + inv.returned_qty
        - inv.sold_qty
        - inv.adjustment_qty
        - inv.closing_inventory
    )
    chk(
        recon == 0,
        "inventory reconciliation failed (opening + receipts + returns - sold - adj != closing)",
    )
    chk(inv.closing_inventory >= 0, "negative closing inventory")
    chk(inv.opening_inventory >= 0, "negative opening inventory")

    inv_s = inv.sort_values(["store_id", "product_id", "date"]).reset_index(drop=True)
    grp = inv_s.groupby(["store_id", "product_id"])
    prev_close = grp.closing_inventory.shift(1)
    prev_date = grp.date.shift(1)
    consec = (inv_s.date - prev_date) == pd.Timedelta(days=1)
    chk(
        inv_s.opening_inventory[consec] == prev_close[consec],
        "opening inventory does not equal previous closing",
    )
    first_row = grp.cumcount() == 0
    chk(
        inv_s.opening_inventory[first_row] == 0,
        "first inventory row of a pair must open at zero",
    )

    mj = sales.merge(
        inv, on=["date", "store_id", "product_id"], how="left", suffixes=("", "_inv")
    )
    chk(mj.sold_qty.notna().all(), "sales rows without matching inventory rows")
    chk(mj.sold_qty == mj.sales_qty, "sold_qty differs between inventory and sales")
    chk(
        mj.returned_qty == mj.returns_qty,
        "returned_qty differs between inventory and sales",
    )

    ri_ = inv.merge(
        sales[["date", "store_id", "product_id"]],
        on=["date", "store_id", "product_id"],
        how="left",
        indicator=True,
    )
    only_inv = ri_[ri_["_merge"] == "left_only"]
    chk(only_inv.adjustment_qty > 0, "inventory row without sales is not a write-off")
    chk(
        (only_inv.sold_qty == 0)
        & (only_inv.returned_qty == 0)
        & (only_inv.closing_inventory == 0),
        "write-off row has sales, returns or closing stock",
    )

    if EXPORT_SIMULATOR_TRUTH:
        truth = F["sim_truth_daily.csv"]
        chk(
            ~truth.duplicated(["date", "store_id", "product_id"]).any(),
            "duplicate simulator truth grain",
        )
        chk(
            (truth.true_demand >= 0) & (truth.lost_sales >= 0),
            "negative simulator truth values",
        )
        chk(
            len(truth) == len(sales),
            "simulator truth rows differ from observed sales rows",
        )
        tj = sales.merge(truth, on=["date", "store_id", "product_id"], how="left")
        chk(tj.true_demand.notna().all(), "observed sales row missing simulator truth")
        chk(
            tj.true_demand == tj.sales_qty + tj.lost_sales,
            "true_demand != gross sales_qty + lost_sales",
        )

    # ---- 10. Replenishment --------------------------------------
    chk(
        rp.received_qty.sum() == inv.received_qty.sum(),
        "received quantity differs between replenishment and inventory",
    )
    chk(
        (rp.order_status == "received") == rp.actual_arrival.notna(),
        "actual_arrival inconsistent with order_status",
    )
    chk(
        rp.received_qty[rp.order_status == "cancelled"] == 0,
        "cancelled orders have received quantity",
    )
    chk(
        rp.received_qty[rp.order_status == "received"]
        == rp.order_qty[rp.order_status == "received"],
        "received orders must be received in full",
    )
    chk(
        rp.actual_arrival.isna() | (rp.actual_arrival >= rp.order_date),
        "arrival before order date",
    )

    arrivals = rp[rp.actual_arrival.notna()].merge(
        asr[["store_id", "product_id", "effective_from", "effective_to"]],
        on=["store_id", "product_id"],
        how="left",
    )
    chk(
        arrivals.effective_from.notna().all(),
        "receipt for a pair with no assortment record",
    )
    chk(
        (arrivals.actual_arrival >= arrivals.effective_from)
        & (
            arrivals.effective_to.isna()
            | (arrivals.actual_arrival < arrivals.effective_to)
        ),
        "receipt on a day the store-product pair is not active",
    )

    rec_rp = (
        rp[rp.received_qty > 0]
        .groupby(["store_id", "product_id", "actual_arrival"])
        .received_qty.sum()
    )
    rec_inv = (
        inv[inv.received_qty > 0]
        .groupby(["store_id", "product_id", "date"])
        .received_qty.sum()
    )
    rec_inv.index = rec_inv.index.set_names(
        ["store_id", "product_id", "actual_arrival"]
    )
    j = pd.concat([rec_rp.rename("rp"), rec_inv.rename("inv")], axis=1).fillna(0)
    chk(j.rp == j.inv, "daily receipts differ between replenishment and inventory")

    # ---- 11. Campaign and date semantics -------------------------
    promo = F["promotions.csv"]
    chk((promo.marketing_spend >= 0).all(), "negative campaign marketing budget")
    chk(
        (sales.promo_id.isna() | sales.promo_id.isin(promo.promo_id)).all(),
        "sales row references an unknown promotion",
    )
    chk(
        pd.to_datetime(F["dim_date.csv"].full_date).min()
        == pd.Timestamp(f"{START_YEAR}-01-01"),
        "calendar start does not match configured complete-year horizon",
    )
    chk(
        pd.to_datetime(F["dim_date.csv"].full_date).max()
        == pd.Timestamp(f"{END_YEAR}-12-31"),
        "calendar end does not match configured complete-year horizon",
    )

    # ---- Report ---------------------------------------------------
    if errs:
        print("❌ Validation failed:")
        for e in errs:
            print("   -", e)
        raise SystemExit(1)
    print("✅ All validation checks passed")


validate()
