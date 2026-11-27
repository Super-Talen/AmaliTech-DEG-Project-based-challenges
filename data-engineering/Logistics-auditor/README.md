# The "Last Mile" Logistics Auditor: Delivery Performance Audit

**Author:** Jok Akech Atem Mabior · **Client:** Veridi Logistics · **Question from the CEO:** *"Are we failing specific regions, or is this a nationwide problem?"*

---

## A. Executive Summary

Across 96,470 delivered orders, **6.8% arrived after the promised date**. The CEO's hunch is half right: estimates are inaccurate (only 8% land within ±3 days), but nationally they are too *cautious*, and the median parcel arrives 12 days early. The broken promises are **regional**. **All nine Northeast states** are above average (Alagoas 21%, Maranhão 17%), and **Rio de Janeiro** alone holds 23% of all late orders, so the **Northeast + Rio make up 22% of orders but 40% of late orders**. On top of that, two **nationwide** peak-season breakdowns (Black Friday 2017 and Feb–Mar 2018) made every region 2.7–4.4x worse at once. Lateness is what drives bad reviews (4.29★ on time vs **1.74★** when 5+ days late), and in **72% of late orders the seller shipped on time and the carrier caused the delay**. The fix is route-based delivery estimates and better carriers on the Northeast and Rio routes.

## B. Project Links

| Deliverable | Link |
|---|---|
| 📓 **Notebook** (Google Colab) | [Open in Colab](https://colab.research.google.com/github/Super-Talen/AmaliTech-DEG-Project-based-challenges/blob/main/data-engineering/Logistics-auditor/delivery_audit.ipynb) · in this folder: [`delivery_audit.ipynb`](delivery_audit.ipynb) and the HTML export [`delivery_audit.html`](delivery_audit.html) |
| 📊 **Dashboard** (Streamlit Cloud, public) | [Open the live dashboard](https://amalitech-deg-project-based-challenges-qladzre9ke2jl7er2e3bfu.streamlit.app/) · source: [`app.py`](app.py) |
| 🎞️ **Presentation** (slides) | [Delivery_Audit_Presentation.pdf](https://github.com/Super-Talen/AmaliTech-DEG-Project-based-challenges/blob/main/data-engineering/Logistics-auditor/presentation/Delivery_Audit_Presentation.pdf) · editable version: [`.pptx`](presentation/Delivery_Audit_Presentation.pptx) |

## C. Technical Explanation

### Data cleaning

| Problem found | How it was handled |
|---|---|
| **Duplicate reviews:** 547 orders have 2+ reviews (551 extra rows). A plain join would copy those orders. | Kept **one review per order**, the most recent (`review_answer_timestamp`). It is the customer's final opinion. |
| **Risk of row duplication in joins** | Every join uses `validate="one_to_one"` and an `assert` checks the master table still has exactly **99,441 rows = 99,441 orders**. Left joins keep the 768 orders that have no review. |
| **Orders that were never delivered** (canceled, unavailable, still shipping…) and **8 "delivered" orders with no delivery date** | Not deleted. Flagged as `Not Delivered` (2,971 orders, 3.0%) and **excluded from all delay maths**. Only `order_status = delivered` *with* a real delivery date is measured. |
| **Time-of-day noise:** the estimated date is a date only (midnight), while the delivery date includes a time | Both are compared as **calendar days**. A parcel delivered at 3 pm *on* the promised day is On Time, not "0.6 days late". |
| **`Days_Difference`** | `order_estimated_delivery_date − order_delivered_customer_date`. Positive = early, negative = late. Status: **On Time** (≥ 0), **Late** (1–5 days late), **Super Late** (> 5 days late). |
| **Order items are 1-to-many** (one order, many products) | For category analysis each order gets **one** category: that of its most expensive item. This avoids double-counting orders. |
| **Two categories missing from the translation file** (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`) | Added by hand to the English lookup. |
| **"Remote" needs a distribution centre**, but the data has no warehouse table | São Paulo is used as the hub (60% of sellers, 71% of items ship from SP). State centre points = median lat/lng of the state's zip codes (median ignores GPS outliers). Distance is calculated with the Haversine formula. |
| **Impossible journeys** (24 orders delivered *before* reaching the carrier, or with no carrier date) | Excluded only from the seller-vs-carrier section. |

### Candidate's Choice: the "Delay Blame Split" (seller or carrier?)

**What it is:** every order's journey is split into two legs:
- **Seller handling:** purchase → parcel handed to the carrier
- **Carrier transit:** carrier → customer's door

Each late order is then **blamed** on the seller if they handed the parcel over after their contractual `shipping_limit_date` (from the order-items table). Otherwise the delay is blamed on carrier transit. The dashboard has a dedicated tab for this, filterable by region, state and month.

**What it found:** carrier transit grows from 8 days (on-time orders) to 19 days (Late) and 34 days (Super Late). Seller handling only moves from 3 to 5–7 days. **72% of late orders were carrier-caused**, rising to **78–86%** in the worst states (AL, CE, BA, PI, RJ).

**Why it matters to the business:** knowing *that* we are late in the Northeast is not enough to act. Veridi also needs to know **who to fix**. The two causes need completely different (and differently priced) actions:
- Seller-caused delays → seller SLAs, penalties, onboarding.
- Carrier-caused delays → renegotiate carrier contracts, add a regional carrier, and set route-based delivery estimates.

Without this split, the natural reaction to bad reviews is to pressure sellers. The data shows that would target only ~28% of the problem. This analysis sends the budget to where most of the late days actually happen.

### Bonus: Translation challenge
Product categories are shown in English via `product_category_name_translation.csv` (plus the two manual additions above). Result: **category is not the root cause**. The 15 largest categories all sit between 5.4% and 8.1% late, close to the national 6.8%. Office furniture takes much longer to arrive (20 days vs 12.5 for electronics), but its promises are padded too, so it is late only slightly more often (8.1% vs 7.7%).

---

## Key findings (detail)

| # | Finding | Evidence |
|---|---|---|
| 1 | Promises are broken in **6.8%** of deliveries; estimates are mostly too cautious | Median parcel arrives 12 days early; 74% arrive more than a week early |
| 2 | Failure is **regional**: Northeast + Rio de Janeiro | AL 21%, MA 17%, SE 15%, PI/CE 14%, RJ 12% vs 6.8% national |
| 3 | "Remote" alone is **not** the cause, the **buffer** is | Distance vs late % correlation only 0.20. The far North (AM, AP, AC, RO) is late only ~3% thanks to ~19-day buffers; the Northeast gets ~11 days, the same as the Southeast, even though its deliveries take twice as long |
| 4 | Two **nationwide** spikes | Nov 2017 (12% late), Feb 2018 (14%), Mar 2018 (19%), with every region 2.7–4.4x worse |
| 5 | Late delivery **drives** bad reviews | 4.29★ → 2.99★ → 1.74★; late orders = 7% of reviews but 37% of all 1★ reviews |
| 6 | The **carrier** causes most delays | 72% of late orders were handed to the carrier on time |

![Late % by state](charts/02_late_pct_by_state.png)
![Delay vs review](charts/07_delay_vs_review.png)
![Blame split](charts/09_blame_split.png)

## Recommendations
1. **Route-based delivery estimates:** set the promise per state × carrier from real transit history, giving Northeast and Rio routes a buffer that matches their reliability.
2. **Fix the last mile:** renegotiate SLAs or add a regional carrier on the Northeast and Rio routes.
3. **Peak-season plan:** add carrier capacity and widen estimates automatically around Black Friday and after Carnival.
4. **Proactive alerts:** message the customer as soon as a parcel passes its promised date, before they write the review.

---

## How to reproduce

1. Put the [Olist dataset CSVs from Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) **in the same folder as the notebook** (they are git-ignored and not committed). **In Google Colab, or anywhere the CSVs are missing, just click "Run all"**: the notebook downloads the dataset from Kaggle's public link automatically (no Kaggle account needed).
2. `pip install -r requirements.txt`
3. Run `delivery_audit.ipynb` top to bottom. It uses relative paths only, saves every chart to `charts/`, and writes the small `dashboard_data.csv` + `state_points.csv` files used by the dashboard.
4. Dashboard: `streamlit run app.py`

## Repository structure

```
├── delivery_audit.ipynb        # the analysis notebook (Stories 1-6)
├── delivery_audit.html         # HTML export of the notebook (charts visible without running)
├── app.py                      # Streamlit dashboard
├── dashboard_data.csv          # cleaned one-row-per-order data for the dashboard (output of the notebook)
├── state_points.csv            # state centre points + distance from São Paulo
├── charts/                     # every chart as PNG
├── presentation/               # slide deck (.pdf + .pptx)
├── requirements.txt
└── .gitignore                  # keeps the raw Kaggle CSVs out of the repo
```
