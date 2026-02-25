# 🏦 NBFC Loan Portfolio Risk Analytics

End-to-end data analytics project simulating a real Non-Banking Financial Company's (NBFC) loan portfolio. Built from scratch — database design, synthetic data generation, ETL pipeline, SQL analytics, and Power BI dashboards.

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18.2-blue)
![Python](https://img.shields.io/badge/Python-3.12-green)
![Power BI](https://img.shields.io/badge/Power%20BI-Desktop-yellow)
![Status](https://img.shields.io/badge/Status-Completed-brightgreen)

---

## 📊 Dashboard Preview

### Portfolio Overview
![Portfolio Overview](screenshots/page1_portfolio_overview.png)

### Trends Analysis
![Trends](screenshots/page2_trends.png)

### Risk Analysis
![Risk Analysis](screenshots/page3_risk_analysis.png)

---

## 🎯 Business Problem

An NBFC needs to monitor its loan portfolio health, identify risky segments, track collection efficiency, and detect early warning signals of borrower distress. This project builds a complete analytics solution from raw data to executive dashboards.

---

## 🏗️ Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Synthetic   │────▶│     ETL      │────▶│  PostgreSQL   │────▶│   Power BI   │
│   Data Gen    │     │   Pipeline   │     │  Star Schema  │     │  Dashboards  │
│  (Python)     │     │  (Python)    │     │  (7 Tables)   │     │  (3 Pages)   │
└──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
     50K borrowers      Clean & Transform     Dimensional Model     Interactive
     80K loans          Validate & Load       Fact & Dimension       Visualizations
     1.3M payments      Quarantine rejects    Indexed & Optimized    KPI Cards & Charts
```

---

## 📁 Project Structure

```
loan-portfolio-analytics/
├── etl/
│   ├── generate_data.py          # Synthetic data generation (50K borrowers, 80K loans, 1.3M payments)
│   ├── etl_pipeline.py           # Extract, Transform, Load pipeline with logging
│   └── etl_pipeline.log          # Pipeline execution log
├── sql/
│   └── lending_analytics_queries.sql  # 10 advanced analytics queries
├── raw_data/
│   ├── borrowers_raw.csv         # Raw borrower data with intentional quality issues
│   ├── loans_raw.csv             # Raw loan data with duplicates and errors
│   ├── payments_raw.csv          # 1.3M payment records
│   ├── geography.csv             # 25 Indian cities with tier classification
│   └── products.csv              # 6 loan products
├── quarantine/
│   ├── borrower_duplicates.csv          # 500 duplicate borrowers
│   ├── borrower_invalid_bureau_scores.csv  # 223 invalid scores
│   ├── loan_id_duplicates.csv           # 159 duplicate loans
│   └── loans_invalid_borrower_or_product.csv
├── portfolio_loans.pbix          # Power BI dashboard file
└── README.md
```

---

## 🗄️ Database Design — Star Schema

### Dimension Tables
| Table | Rows | Description |
|-------|------|-------------|
| `dim_dates` | 4,018 | Calendar dimension (2020-2030) with fiscal year (Indian Apr-Mar) |
| `dim_geography` | 25 | Indian cities — Tier 1 (7), Tier 2 (9), Tier 3 (9) across 5 regions |
| `dim_products` | 6 | Loan products — Personal, Consumer, Vehicle, SME, Gold |
| `dim_borrowers` | 50,000 | SCD Type 2 — tracks historical changes in borrower profiles |

### Fact Tables
| Table | Rows | Description |
|-------|------|-------------|
| `fact_loans` | 80,000 | One row per loan — amounts, DPD, status, tenure |
| `fact_payments` | 1,375,149 | One row per EMI — due/paid dates, amounts, payment mode |

### Key Design Decisions
- **Surrogate keys** on all dimensions for stable joins
- **SCD Type 2** on borrowers for historical point-in-time analysis
- **Integer date keys** (YYYYMMDD) for fast joins to date dimension
- **Soft delete** pattern (is_active flag) on products
- **CHECK constraints** for data integrity (bureau score 300-900, DPD buckets, loan status)
- **Partial indexes** on dim_borrowers (is_current = TRUE) for query performance
- **Composite indexes** on frequently joined columns

---

## 🔄 ETL Pipeline

### Pipeline Flow
```
Extract (CSV) → Validate → Transform → Load (PostgreSQL)
                    ↓
              Quarantine (rejected records)
```

### Data Quality Issues Handled
| Issue | Count | Resolution |
|-------|-------|------------|
| Duplicate borrowers | 500 | Deduplicated, kept first occurrence |
| Null income values | ~1,000 | Imputed with median by employment type |
| Invalid bureau scores | 223 | Replaced with median of valid scores |
| Inconsistent gender values | ~500 | Standardized mapping (M→Male, F→Female) |
| Duplicate loan IDs | 159 | Deduplicated, kept first |
| Negative principal amounts | 265 | Converted to absolute value |
| Swapped dates | 430 | Application/disbursement dates corrected |

### Performance
| Stage | Time |
|-------|------|
| Extract (3 files) | 1.2 sec |
| Transform borrowers | 0.08 sec |
| Transform loans | 0.14 sec |
| Transform payments | 0.93 sec |
| Load dim_borrowers (50K) | 1.3 sec |
| Load fact_loans (80K) | 5.8 sec |
| Load fact_payments (1.3M) | 80 sec |
| **Total Pipeline** | **107 sec** |

---

## 📈 SQL Analytics — 10 Queries

### Query 1: Portfolio Overview
Single query producing executive-level KPIs.

| Metric | Value |
|--------|-------|
| AUM | ₹3,031.94 Crore |
| Active Loans | 55,716 |
| NPA Rate | 3.66% |
| Avg Ticket Size | ₹8,07,186 |

### Query 2: Monthly Disbursement Trend (MoM Growth)
Seasonal patterns identified — Oct-Nov spike (Diwali), January drop (post-festive).

### Query 3: Product-wise Performance
Consumer Durable has highest NPA (4.16%), Two-Wheeler lowest (2.05%) — secured vs unsecured impact.

### Query 4: Geographic Risk Analysis
Guwahati (6.47%) and Patna (5.78%) flagged as high-risk cities. NPA not strictly tier-correlated.

### Query 5: Collection Efficiency
Declining from 94% (2021) to 91.5% (2024) — 2% drop = ₹3 Cr/month less collected.

### Query 6: Borrower Risk Segmentation
High Risk + Salaried (6.30% NPA, 13,901 loans) identified as the danger segment.

### Query 7: Vintage Analysis
2021 vintages: 5-7% NPA. 2023 vintages: 2-3% NPA. Credit quality improving over time.

### Query 8: Payment Mode Analysis
NACH dominates (50%), Cash smallest (5%). NULL payment mode = bounced/overdue EMIs.

### Query 9: Bounce Rate Trend
Gradually increasing from ~3.7% (2021) to ~4.9% (2024). Approaching 5% red line.

### Query 10: Borrower 360 View
Complete borrower profile — personal info, loan summary, payment behavior in one query using CTEs and CROSS JOIN.

---

## 📊 Power BI Dashboards

### Page 1: Portfolio Overview
- KPI cards (AUM, Total Loans, NPA Rate, Avg Ticket Size)
- DPD distribution donut chart
- Loan status bar chart
- Product-wise disbursement
- Monthly disbursement trend

### Page 2: Trends
- Collection efficiency trend (amount due vs collected)
- Bounce rate by year

### Page 3: Risk Analysis
- NPA rate by city (geographic risk)
- Risk category distribution
- Product NPA comparison

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| Database | PostgreSQL 18.2 |
| Data Generation | Python (Faker, NumPy, Pandas) |
| ETL | Python (SQLAlchemy, psycopg2) |
| Analytics | SQL (Window functions, CTEs, CASE WHEN) |
| Visualization | Power BI Desktop |
| Version Control | Git & GitHub |

---

## 🚀 How to Run

### Prerequisites
- PostgreSQL 18.2+
- Python 3.12+
- Power BI Desktop

### Setup
```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/loan-portfolio-analytics.git
cd loan-portfolio-analytics

# Install Python dependencies
pip install pandas numpy faker sqlalchemy psycopg2-binary

# Create database and user in PostgreSQL
psql -U postgres
CREATE DATABASE nbfc_lending;
CREATE USER loan_analyst WITH PASSWORD 'admin';
GRANT ALL PRIVILEGES ON DATABASE nbfc_lending TO loan_analyst;

# Generate synthetic data
cd etl
python generate_data.py

# Run ETL pipeline
python etl_pipeline.py

# Open Power BI dashboard
# Open portfolio_loans.pbix and update data source connection
```

---

## 📚 Key Concepts Demonstrated

- **Star Schema** dimensional modeling (Kimball methodology)
- **SCD Type 2** for slowly changing dimensions
- **Surrogate vs Natural keys**
- **ETL pipeline** with validation, transformation, and quarantine workflow
- **Window functions** (LAG, SUM OVER, ROW_NUMBER)
- **CTEs** for complex multi-step queries
- **Vintage/Cohort analysis** — standard in lending analytics
- **NBFC domain knowledge** — DPD, NPA, FOIR, AUM, collection efficiency

---

## 👤 Author

**Your Name**
- LinkedIn: [linkedin.com/in/saikarthik-nimmagadda]
- Name: N.G.A.Sai Karthik 
