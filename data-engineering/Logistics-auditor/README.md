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

---

<br>

> **Original challenge brief below** (unchanged)

# Project Brief: The "Last Mile" Logistics Auditor

**Client:** Veridi Logistics (Global E-Commerce Aggregator)
**Deliverable:** Public Dashboard, Code Notebook & Insight Presentation

---

## 1. Business Context

**Veridi Logistics** manages shipping for thousands of online sellers. Recently, the CEO has noticed a spike in negative customer reviews. She has a "gut feeling" that the problem isn't just that packages are late, but that the estimated delivery dates provided to customers are wildly inaccurate (i.e., we are over-promising and under-delivering).

She needs you to audit the delivery data to find the root cause. She specifically wants to know: **"Are we failing specific regions, or is this a nationwide problem?"**

Your job is to build a "Delivery Performance" audit tool that connects the dots between **Logistics Data** (when a package arrived) and **Customer Sentiment** (how they rated the experience).

## 2. The Data

You will use the **Olist E-Commerce Dataset**, a real commercial dataset from a Brazilian marketplace. This is a relational database dump, meaning the data is split across multiple CSV files.

- **Source:** [Kaggle - Olist Brazilian E-Commerce Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
- **Key Files to Use:**
  - `olist_orders_dataset.csv` (The central table)
  - `olist_order_reviews_dataset.csv` (Sentiment)
  - `olist_customers_dataset.csv` (Location)
  - `olist_products_dataset.csv` (Categories)

## 3. Tooling Requirements

You have the flexibility to choose your development environment:

- **Option A (Recommended):** Use a cloud-hosted notebook like **Google Colab**, or **Deepnote**, etc.
- **Option B:** Use a local **Jupyter Notebook** or **VS Code**.
  - _Condition:_ If you choose this, you must ensure your code is reproducible. Do not reference local file paths (e.g., `C:/Downloads/...`). Assume the dataset is in the same folder as your notebook.
- **Dashboarding:** The final output must be a **publicly accessible link** (e.g., Tableau Public, Google Looker Studio, Streamlit Cloud, or PowerBI Web, etc.).

---

## 4. User Stories & Acceptance Criteria

### Story 1: The Schema Builder

**As a** Data Engineer,
**I want** to join the Orders, Reviews, and Customers tables into a single master dataset,
**So that** I can analyze a customer's location and their review score in the same row.

- **Acceptance Criteria:**
  - Load the raw CSVs into your notebook.
  - Perform the correct joins (e.g., join Reviews to Orders on `order_id`, join Customers to Orders on `customer_id`).
  - **Check:** Ensure you don't accidentally duplicate rows (a common error with 1-to-many joins).

### Story 2: The "Real" Delay Calculator

**As a** Logistics Manager,
**I want** to know the difference between the "Estimated Delivery Date" and the "Actual Delivery Date,"
**So that** I can see how often we are lying to customers.

- **Acceptance Criteria:**
  - Create a new calculated column: `Days_Difference` = `order_estimated_delivery_date` - `order_delivered_customer_date`.
  - Classify orders into statuses: "On Time", "Late", and "Super Late" (> 5 days late).
  - Handle missing values: Some orders were never delivered (`order_status` = 'canceled' or 'unavailable'). These should be excluded or flagged separately.

### Story 3: The Geographic Heatmap

**As a** Regional Director,
**I want** to see which specific States (`customer_state`) have the highest percentage of late deliveries,
**So that** I can focus my repair efforts on the worst regions.

- **Acceptance Criteria:**
  - Calculate the % of late orders per State.
  - Visualize this on a map or a bar chart.
  - **Insight:** Identify if "Remote" states (far from the distribution center) are disproportionately affected.

### Story 4: The Sentiment Correlation

**As a** Customer Success Lead,
**I want** to see if late deliveries actually cause bad reviews,
**So that** I can prove to the CEO that logistics is the problem.

- **Acceptance Criteria:**
  - Create a visualization comparing "Delivery Delay (Days)" vs "Average Review Score (1-5)".
  - Show the average review score for "On Time" orders vs. "Late" orders.

---

## 5. Bonus User Story: The "Translation" Challenge

**As a** Global Analyst,
**I want** to see product categories in **English**, not Portuguese,
**So that** I can understand if "Furniture" is harder to ship than "Electronics".

- **Acceptance Criteria:**
  - The `product_category_name` is in Portuguese (e.g., `cama_mesa_banho`).
  - Use the `product_category_name_translation.csv` file included in the dataset (or create your own mapping) to translate these into English for your final dashboard.

---

## 6. The "Candidate's Choice" Challenge

**As a** Creative Problem Solver,
**I want** to include one extra feature or analysis that adds specific business value,
**So that** I can demonstrate my ability to think beyond the basic requirements.

- **Instructions:**
  - Add one more metric, chart, or drill-down.
  - **Requirement:** You must justify _why_ this feature matters to the business in your README.

---

## 7. Submission Guidelines

Please edit this `README.md` file in your forked repository to include the following three sections at the top:

### A. The Executive Summary

- A 3-5 sentence summary of your findings.

### B. Project Links

- **Link to Notebook:** (e.g., Google Colab, etc.). _Ensure sharing permissions are set to "Anyone with the link can view"._
- **Link to Dashboard:** (e.g., Tableau Public, etc.).
- **Link to Presentation:** A link to a short slide deck (PDF/PPT) AND (Optional) a 2-minute video walkthrough (YouTube) explaining your results.

### C. Technical Explanation

- Briefly explain how you handled the "Data Cleaning".
- Explain your "Candidate's Choice" addition.

**Important Note on Code Submission:**

- Upload your `.ipynb` notebook file to the repo.
- **Crucial:** Also upload an **HTML or PDF export** of your notebook so we can see your charts even if GitHub fails to render the notebook code.
- Once you are ready, please fill out the [Official Submission Form Here](https://forms.cloud.microsoft/e/CeQN2mCyUr) with your links

---

## 🛑 CRITICAL: Pre-Submission Checklist

**Before you submit your form, you MUST complete this checklist.**

> ⚠️ **WARNING:** If you miss any of these items, your submission will be flagged as "Incomplete" and you will **NOT** be invited to an interview.
>
> **We do not accept "permission error" excuses. Test your links in Incognito Mode.**

### 1. Repository & Code Checks

- [ ] **My GitHub Repo is Public.** (Open the link in a Private/Incognito window to verify).
- [ ] **I have uploaded the `.ipynb` notebook file.**
- [ ] **I have ALSO uploaded an HTML or PDF export** of the notebook.
- [ ] **I have NOT uploaded the massive raw dataset.** (Use `.gitignore` or just don't commit the CSV).
- [ ] **My code uses Relative Paths.**

### 2. Deliverable Checks

- [ ] **My Dashboard link is publicly accessible.** (No login required).
- [ ] **My Presentation link is publicly accessible.** (Permissions set to "Anyone with the link can view").
- [ ] **I have updated this `README.md` file** with my Executive Summary and technical notes.

### 3. Completeness

- [ ] I have completed **User Stories 1-4**.
- [ ] I have completed the **"Candidate's Choice"** challenge and explained it in the README.

**✅ Only when you have checked every box above, proceed to the submission form.**

---
