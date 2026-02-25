import pandas as pd
import numpy as np
from faker import Faker
from datetime import datetime, timedelta
import random
import os

fake = Faker('en_IN') 

np.random.seed(42)
random.seed(42)

NUM_BORROWERS = 50000
NUM_LOANS = 80000
DATE_START = datetime(2021,1,1)
DATE_END = datetime(2024,12,31)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'raw_data')
os.makedirs(OUTPUT_DIR, exist_ok=True)

GEOGRAPHY_DATA = [
    # (city, state, region, pin_code, tier, weight)
    ("Mumbai", "Maharashtra", "West", "400001", 1, 15),
    ("Delhi", "Delhi", "North", "110001", 1, 14),
    ("Bangalore", "Karnataka", "South", "560001", 1, 12),
    ("Hyderabad", "Telangana", "South", "500001", 1, 8),
    ("Chennai", "Tamil Nadu", "South", "600001", 1, 7),
    ("Pune", "Maharashtra", "West", "411001", 1, 6),
    ("Kolkata", "West Bengal", "East", "700001", 1, 5),
    ("Ahmedabad", "Gujarat", "West", "380001", 2, 4),
    ("Jaipur", "Rajasthan", "North", "302001", 2, 3),
    ("Lucknow", "Uttar Pradesh", "North", "226001", 2, 3),
    ("Indore", "Madhya Pradesh", "Central", "452001", 2, 2),
    ("Nagpur", "Maharashtra", "West", "440001", 2, 2),
    ("Chandigarh", "Punjab", "North", "160001", 2, 2),
    ("Coimbatore", "Tamil Nadu", "South", "641001", 2, 2),
    ("Bhopal", "Madhya Pradesh", "Central", "462001", 2, 2),
    ("Patna", "Bihar", "East", "800001", 2, 1.5),
    ("Varanasi", "Uttar Pradesh", "North", "221001", 3, 1),
    ("Rajkot", "Gujarat", "West", "360001", 3, 1),
    ("Agra", "Uttar Pradesh", "North", "282001", 3, 1),
    ("Nashik", "Maharashtra", "West", "422001", 3, 1),
    ("Jodhpur", "Rajasthan", "North", "342001", 3, 0.8),
    ("Ranchi", "Jharkhand", "East", "834001", 3, 0.7),
    ("Guwahati", "Assam", "East", "781001", 3, 0.5),
    ("Dehradun", "Uttarakhand", "North", "248001", 3, 0.5),
    ("Raipur", "Chhattisgarh", "Central", "492001", 3, 0.5),
]

df_geography = pd.DataFrame(GEOGRAPHY_DATA, columns=['city', 'state', 'region', 'pin_code', 'tier', 'weight'])

df_geography['weight'] = df_geography['weight'] / df_geography['weight'].sum()

df_geography.to_csv(f"{OUTPUT_DIR}/geography.csv", index=False )

print(f"Geography: {len(df_geography)} rows Saved")



PRODUCTS = [
    # (code, name, type, min_tenure, max_tenure, min_rate, max_rate, fee, secured, min_amount, max_amount, weight)
    ("PL-001", "Personal Loan - Salaried", "Personal", 12, 60, 10.5, 18.0, 1.5, False, 50000, 1500000, 40),
    ("PL-002", "Personal Loan - Self Employed", "Personal", 12, 48, 12.0, 22.0, 2.0, False, 100000, 2000000, 15),
    ("CL-001", "Consumer Durable Loan", "Consumer", 3, 24, 0.0, 16.0, 0.5, False, 10000, 500000, 20),
    ("VL-001", "Two-Wheeler Loan", "Vehicle", 12, 48, 8.5, 15.0, 1.0, True, 30000, 300000, 10),
    ("SME-001", "SME Business Loan", "SME", 12, 60, 14.0, 24.0, 2.5, False, 500000, 5000000, 10),
    ("GL-001", "Gold Loan", "Gold", 3, 24, 7.0, 12.0, 0.5, True, 20000, 2500000, 5),
]

df_products = pd.DataFrame(PRODUCTS, columns=['code', 'name', 'type', 'min_tenure', 'max_tenure', 'min_rate', 'max_rate', 'fee_percent', 'secured', 'min_amount', 'max_amount', 'weight'])
df_products['weight'] = df_products['weight'] / df_products['weight'].sum()
df_products.to_csv(f"{OUTPUT_DIR}/products.csv", index=False)
print(f"Products: {len(df_products)} rows Saved")


def generate_borrowers(borrower_num):
    borrower_id = f"BRW-{borrower_num:06d}"
    
    employment_type = np.random.choice(["Salaried","Self-Employed","Business"], p=[0.55,0.25,0.2])

    income_monthly = 0
    if employment_type == "Salaried":
        income_monthly = np.random.lognormal(mean=10.6, sigma=0.5)
    elif employment_type == "Self-Employed":
        income_monthly = np.random.lognormal(mean=10.8, sigma=0.7)
    else: # employment_type == "Business"
        income_monthly = np.random.lognormal(mean=11.0, sigma=0.8)
       
    income_monthly = max(15000,income_monthly)
    income_monthly = min(income_monthly, 5000000)
    income_monthly = round(income_monthly,2)

    income_factor = min(income_monthly / 100000, 2) 
    base_score = np.random.normal(700 + income_factor * 20, 80)
    bureau_score = int(np.clip(base_score, 300, 900))

    risk_category = ""
    if bureau_score >= 750:
        risk_category = "Low"
    elif bureau_score >= 650:
        risk_category = "Medium"
    elif bureau_score >= 550:
        risk_category = "High"
    else:
        risk_category = "Very High" 

    age = int(np.clip(np.random.normal(35,8),21,65))
    gender = np.random.choice(["Male","Female","Other"], p=[0.65,0.33,0.02])

    foir = round(np.random.uniform(0.15, 0.70), 2)

    full_name = fake.name()
    employer_name = fake.company() if "Salaried" in employment_type else None
    bureau_source = np.random.choice(["CIBIL", "Experian"], p=[0.7, 0.3])

    return {
        "borrower_id": borrower_id,
        "full_name": full_name,
        "age": age,
        "gender": gender,
        "employment_type": employment_type,
        "employer_name": employer_name, 
        "income_monthly": income_monthly,
        "bureau_score": bureau_score,
        "risk_category": risk_category,
        "foir": foir,
        "bureau_source": bureau_source,
        "scd_start_date": "2021-01-01",
        "scd_end_date": "9999-12-31",
        "is_current": True 
    }
print("Generating Borrowers...")
borrowers = [generate_borrowers(i) for i in range(1, NUM_BORROWERS + 1)]
df_borrowers = pd.DataFrame(borrowers)
# === INTENTIONAL DATA QUALITY ISSUES ===

# 1. ~2% null income values
null_mask = np.random.random(len(df_borrowers)) < 0.02
df_borrowers.loc[null_mask, 'income_monthly'] = np.nan

# 2. ~1% duplicate rows (same borrower_id, slightly different data)
dup_indices = np.random.choice(len(df_borrowers), size=int(len(df_borrowers) * 0.01), replace=False)
duplicates = df_borrowers.iloc[dup_indices].copy()
duplicates['full_name'] = duplicates['full_name'].apply(lambda x: x.upper())
df_borrowers = pd.concat([df_borrowers, duplicates], ignore_index=True)

# 3. ~0.5% invalid bureau scores
invalid_mask = np.random.random(len(df_borrowers)) < 0.005
df_borrowers.loc[invalid_mask, 'bureau_score'] = np.random.choice([0, -1, 999, 1200], size=invalid_mask.sum())

# 4. ~1% inconsistent gender values
gender_mess_mask = np.random.random(len(df_borrowers)) < 0.01
df_borrowers.loc[gender_mess_mask, 'gender'] = np.random.choice(['M', 'F', 'male', 'FEMALE', ''], size=gender_mess_mask.sum())
df_borrowers.to_csv(f"{OUTPUT_DIR}/borrowers_raw.csv", index=False)
print(f"Borrowers: {len(df_borrowers)} rows Saved")


def calculate_emi(principal, annual_rate, tenure_months):
    if annual_rate == 0:
        return round(principal / tenure_months, 2)
    monthly_rate = annual_rate / (12 * 100)
    emi = principal * monthly_rate * (1 + monthly_rate)**tenure_months / ((1 + monthly_rate)**tenure_months - 1)
    return round(emi, 2)

print("Generating loans...")
loans = []

for i in range(1, NUM_LOANS + 1):
    loan_id = f"LN-{i:06d}"
    
    # Step 1: Pick borrower (Zipf gives some borrowers multiple loans)
    borrower_idx = np.random.zipf(1.8) % len(df_borrowers)
    borrower = df_borrowers.iloc[borrower_idx]
    
    # Step 2: Pick product using weights
    product_idx = np.random.choice(len(PRODUCTS), p=df_products['weight'].values)
    product = df_products.iloc[product_idx]
    
    # Step 3: Pick geography using weights
    geo_idx = np.random.choice(len(GEOGRAPHY_DATA), p=df_geography['weight'].values)
    
    month_weights = [0.07, 0.06, 0.08, 0.07, 0.06, 0.07, 0.08, 0.08, 0.09, 0.11, 0.12, 0.11]
    year = random.randint(DATE_START.year, DATE_END.year)
    month = np.random.choice(range(1, 13), p=month_weights)
    day = random.randint(1, 28)  # 28 to avoid month-end issues (Feb etc.)
    disbursement_date = datetime(year, month, day)

    application_date = disbursement_date - timedelta(days=random.randint(3, 21))

    tenure = random.randint(product['min_tenure'], product['max_tenure']) 
    interest_rate = round(np.random.uniform(product['min_rate'], product['max_rate']), 2)
    max_affordable = borrower['income_monthly'] * 60
    amount = random.randrange(int(product['min_amount']), int(min(product['max_amount'], max_affordable)) + 1, 1000)
    amount = max(amount, int(product['min_amount']))  # ensure minimum

    emi = calculate_emi(amount, interest_rate, tenure)
    maturity_date = disbursement_date + timedelta(days=tenure * 30)

    default_score = 0
    if borrower['bureau_score'] < 600: default_score += 3
    elif borrower['bureau_score'] < 700 : default_score += 1
    if borrower['foir'] > 0.55: default_score += 2
    if borrower['foir'] > 0.40 : default_score += 1
    if GEOGRAPHY_DATA[geo_idx][3] == 3: default_score += 1
    if product['type'] == 'Personal': default_score += 1
    if amount > borrower['income_monthly'] * 40: default_score += 2

    is_defaulting = random.random() < (default_score/20)

    if is_defaulting:
        current_dpd = np.random.choice(
            [30, 45, 60, 75, 90, 120, 180, 270, 360],
            p=[0.20, 0.15, 0.15, 0.10, 0.10, 0.10, 0.08, 0.07, 0.05]
        )
    else:
        current_dpd = np.random.choice(
            [0, 0, 0, 0, 5, 10, 15, 25],
            p=[0.50, 0.15, 0.10, 0.05, 0.08, 0.05, 0.04, 0.03]
        )

    # DPD bucket
    if current_dpd == 0:
        dpd_bucket = "Current"
    elif current_dpd <= 30:
        dpd_bucket = "1-30"
    elif current_dpd <= 60:
        dpd_bucket = "31-60"
    elif current_dpd <= 90:
        dpd_bucket = "61-90"
    else:
        dpd_bucket = "90+"

    # Loan status
    months_since_disb = (DATE_END - disbursement_date).days / 30
    if current_dpd > 360:
        status = "Written-Off"
    elif current_dpd > 180 and random.random() < 0.3:
        status = "Settled"
    elif months_since_disb > tenure and current_dpd == 0:
        status = "Closed"
    else:
        status = "Active"

    # Outstanding amount
    months_paid = max(0, int(months_since_disb) - (current_dpd // 30))
    principal_paid_ratio = min(1.0, months_paid / tenure)
    outstanding = round(amount * (1 - principal_paid_ratio * 0.7), 2)
    if status == "Closed":
        outstanding = 0

    max_dpd_ever = max(current_dpd, random.randint(0, current_dpd + 30))
    bounces = min(current_dpd // 30, random.randint(0, 5))

    loans.append({
        "loan_id": loan_id,
        "borrower_id": borrower['borrower_id'],
        "product_code": product['code'],
        "geography_key": geo_idx + 1,
        "application_date": application_date.strftime("%Y-%m-%d"),
        "disbursement_date": disbursement_date.strftime("%Y-%m-%d"),
        "maturity_date": maturity_date.strftime("%Y-%m-%d"),
        "principal_amount": amount,
        "interest_rate": interest_rate,
        "tenure_months": tenure,
        "emi_amount": emi,
        "total_disbursed": round(amount * (1 + product['fee_percent'] / 100), 2),
        "current_outstanding": outstanding,
        "total_paid": round(amount - outstanding + (emi * months_paid * 0.3), 2),
        "current_dpd": int(current_dpd),
        "max_dpd_ever": int(max_dpd_ever),
        "dpd_bucket": dpd_bucket,
        "loan_status": status,
        "number_of_bounces": int(bounces),
    })

    if i % 20000 == 0:
        print(f"  ... generated {i:,} loans")

df_loans = pd.DataFrame(loans)

# Intentional data quality issues
neg_mask = np.random.random(len(df_loans)) < 0.003
df_loans.loc[neg_mask, 'principal_amount'] = df_loans.loc[neg_mask, 'principal_amount'] * -1

date_err_mask = np.random.random(len(df_loans)) < 0.005
for idx in df_loans[date_err_mask].index:
    df_loans.at[idx, 'application_date'] = df_loans.at[idx, 'disbursement_date']
    df_loans.at[idx, 'disbursement_date'] = (pd.to_datetime(df_loans.at[idx, 'application_date']) - timedelta(days=5)).strftime("%Y-%m-%d")

dup_loan_mask = np.random.random(len(df_loans)) < 0.002
dup_loans = df_loans[dup_loan_mask].copy()
df_loans = pd.concat([df_loans, dup_loans], ignore_index=True)

df_loans.to_csv(f"{OUTPUT_DIR}/loans_raw.csv", index=False)
print(f"Loans: {len(df_loans)} rows saved")

print("Generating payments...")
payments = []
payment_counter = 0

for _, loan in df_loans.head(NUM_LOANS).iterrows():
    disb_date = pd.to_datetime(loan['disbursement_date'])
    tenure = loan['tenure_months']
    emi = loan['emi_amount']
    is_defaulting = loan['current_dpd'] > 30
    monthly_rate = loan['interest_rate'] / (12 * 100)

    for emi_num in range(1, tenure + 1):
        due_date = disb_date + pd.DateOffset(months=emi_num)

        if due_date > pd.Timestamp(DATE_END):
            break

        remaining_principal = loan['principal_amount'] * (1 - (emi_num - 1) / tenure)
        interest_comp = round(remaining_principal * monthly_rate, 2)
        principal_comp = round(emi - interest_comp, 2)

        # Payment behavior
        if is_defaulting and emi_num > (tenure * 0.4):
            if random.random() < 0.6:
                payment_status = np.random.choice(["Overdue", "Bounced", "Partial"], p=[0.5, 0.3, 0.2])
            else:
                payment_status = "Paid"
        else:
            if random.random() < 0.92:
                payment_status = "Paid"
            elif random.random() < 0.5:
                payment_status = "Bounced"
            else:
                payment_status = "Partial"

        if payment_status == "Paid":
            days_late = max(0, int(np.random.exponential(3)))
            paid_date = due_date + timedelta(days=days_late)
            amount_paid = emi
        elif payment_status == "Partial":
            days_late = random.randint(5, 45)
            paid_date = due_date + timedelta(days=days_late)
            amount_paid = round(emi * random.uniform(0.3, 0.8), 2)
        elif payment_status == "Bounced":
            days_late = 0
            paid_date = due_date
            amount_paid = 0
        else:
            days_late = max(30, loan['current_dpd'])
            paid_date = None
            amount_paid = 0

        penalty = round(max(0, days_late - 3) * emi * 0.001, 2) if days_late > 3 else 0

        payment_counter += 1
        payments.append({
            "payment_id": f"PAY-{loan['loan_id']}-{emi_num:03d}",
            "loan_id": loan['loan_id'],
            "emi_number": emi_num,
            "due_date": due_date.strftime("%Y-%m-%d"),
            "paid_date": paid_date.strftime("%Y-%m-%d") if paid_date else None,
            "amount_due": emi,
            "amount_paid": amount_paid,
            "principal_component": principal_comp,
            "interest_component": interest_comp,
            "penalty_amount": penalty,
            "payment_mode": np.random.choice(["NACH", "UPI", "Bank Transfer", "Cash"], p=[0.50, 0.25, 0.20, 0.05]) if amount_paid > 0 else None,
            "payment_status": payment_status,
            "dpd_at_payment": days_late,
            "days_late": days_late,
        })

        if payment_counter % 500000 == 0:
            print(f"  ... generated {payment_counter:,} payment records")

df_payments = pd.DataFrame(payments)
df_payments.to_csv(f"{OUTPUT_DIR}/payments_raw.csv", index=False)
print(f"Payments: {len(df_payments):,} rows saved")