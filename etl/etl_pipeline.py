import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
from datetime import datetime
import logging
import time
import os
import sys


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s',
    handlers=[
        logging.FileHandler("etl_pipeline.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

DB_URL = "postgresql://loan_analyst:admin@localhost:5433/nbfc_lending"
engine = create_engine(DB_URL)

BASE_DIR = os.path.join(os.path.dirname(__file__), '..')
RAW_DIR = os.path.join(BASE_DIR, "raw_data")
QUARANTINE_DIR = os.path.join(BASE_DIR, "quarantine")
os.makedirs(QUARANTINE_DIR, exist_ok=True)

def extract(filename):
    filepath = os.path.join(RAW_DIR, filename)
    
    if not os.path.exists(filepath):
        logger.error(f"File not found: {filepath}")
        raise FileNotFoundError(f"{filepath} does not exist")
    
    df = pd.read_csv(filepath)
    logger.info(f"Extracted {filename}: {len(df)} rows, {len(df.columns)} columns")
    return df

def transform_borrowers(df):
    logger.info("Transforming borrowers...")
    start_time = time.time()

    num_duplicates = df.duplicated(subset='borrower_id', keep = 'first').sum()
    logger.warning(f"Found {num_duplicates} duplicate borrower_ids")
    rejects = df[df.duplicated(subset='borrower_id', keep='first')]
    rejects.to_csv(f"{QUARANTINE_DIR}/borrower_duplicates.csv", index=False)
    df = df.drop_duplicates(subset='borrower_id', keep='first')
    logger.info(f"{len(df)} rows after removing duplicates")

    income_nulls = df['income_monthly'].isnull().sum()
    logger.info(f"Found {income_nulls} null values in income")
    group_median = df.groupby('employment_type')['income_monthly'].transform('median')
    df['income_monthly'] = df['income_monthly'].fillna(group_median)
    df['income_monthly'] = df['income_monthly'].fillna(df['income_monthly'].median())
    logger.info(f"Filled null income values with median by employment type")

    gender_mapping = {'M':'Male', 'F':'Female', 'male': 'Male','MALE': 'Male', 'female': 'Female','FEMALE': 'Female','':'Other'}
    df['gender']  = df['gender'].replace(gender_mapping)
    df.loc[~df['gender'].isin(['Male', 'Female', 'Other']), 'gender'] = 'Other'
    logger.info(f"counts by gender{df['gender'].value_counts()}")  

    invalid_mask = (df['bureau_score'] <300) | (df['bureau_score'] > 900) | (df['bureau_score'].isna())
    logger.info(f"Found {invalid_mask.sum()} invalid bureau scores")
    df[invalid_mask].to_csv(f"{QUARANTINE_DIR}/borrower_invalid_bureau_scores.csv", index=False)
    valid_median = df.loc[~invalid_mask, 'bureau_score'].median()
    df.loc[invalid_mask, 'bureau_score'] = valid_median
    logger.info(f"Filled invalid bureau scores with median: {valid_median}")

    conditions = [
        df['bureau_score'] >= 750,
        df['bureau_score'] >= 650,
        df['bureau_score'] >= 550,
    ]
    choices =['Low', 'Medium', 'High']
    df['risk_category'] = np.select(conditions, choices, default='Very High')

    df=df.reset_index(drop=True)
    df['borrower_key'] = range(1, len(df) + 1)
    logger.info(f"Added borrower_key as primary key")

    df['bureau_score'] = df['bureau_score'].astype(int)
    df['age'] = df['age'].astype(int)
    df['income_monthly'] = df['income_monthly'].round(2)
    logger.info(f"time taken for transforming borrowers: {time.time() - start_time:.2f} seconds")
    return df

def transform_loans(df, valid_borrower_ids, valid_product_codes, df_borrowers_clean):    
    start_time = time.time()
    logger.info("Transforming loans...")
    num_loan_id_duplicates = df.duplicated(subset='loan_id', keep = 'first').sum()
    logger.warning(f"Found {num_loan_id_duplicates} duplicate loan_ids")
    df[df.duplicated(subset='loan_id', keep='first')].to_csv(f"{QUARANTINE_DIR}/loan_id_duplicates.csv", index=False)
    df = df.drop_duplicates(subset='loan_id', keep='first')
    logger.info(f"{len(df)} rows after removing duplicate loan_ids")
    borrower_id_mask = ~df['borrower_id'].isin(valid_borrower_ids)
    product_code_mask = ~df['product_code'].isin(valid_product_codes)
    final_mask = borrower_id_mask | product_code_mask
    logger.warning(f"Found {borrower_id_mask.sum()} rows with invalid borrower_id and {product_code_mask.sum()} rows with invalid product_code")
    df[final_mask].to_csv(f"{QUARANTINE_DIR}/loans_invalid_borrower_or_product.csv", index=False)
    df = df[~final_mask]
    neg_mask = df['principal_amount'] < 0
    logger.info(f"Found {neg_mask.sum()} negative principal amounts")
    df.loc[neg_mask, 'principal_amount'] = df.loc[neg_mask, 'principal_amount'].abs()
    logger.info(f"Corrected negative principal amounts{df['principal_amount'].lt(0).sum()} rows")
    df['application_date'] = pd.to_datetime(df['application_date'], errors='coerce')
    df['disbursement_date'] = pd.to_datetime(df['disbursement_date'], errors='coerce')
    df['maturity_date'] = pd.to_datetime(df['maturity_date'], errors='coerce')
    date_mask = df['disbursement_date'] < df['application_date']
    logger.info(f"Found {date_mask.sum()} rows with disbursement date before application date")
    df.loc[date_mask,['application_date','disbursement_date']] = df.loc[date_mask,['disbursement_date','application_date']].values
    conditions = [
        df['current_dpd'] == 0,
        df['current_dpd'] <= 30,
        df['current_dpd'] <= 60,
        df['current_dpd'] <= 90,
    ]
    choices = ['Current', '1-30', '31-60', '61-90']
    df['dpd_bucket'] = np.select(conditions, choices, default='90+')
    df=df.reset_index(drop=True)
    logger.info(f"time taken for transforming loans: {time.time() - start_time:.2f} seconds")
    # Map borrower_id → borrower_key
    borrower_key_map = dict(zip(df_borrowers_clean['borrower_id'], df_borrowers_clean['borrower_key']))
    df['borrower_key'] = df['borrower_id'].map(borrower_key_map)
    
    # Map product_code → product_key (1-based index)
    product_key_map = dict(zip(valid_product_codes, range(1, len(valid_product_codes) + 1)))
    df['product_key'] = df['product_code'].map(product_key_map)
    
    # Create date keys (YYYYMMDD integer format)
    df['disbursement_date_key'] = df['disbursement_date'].dt.strftime('%Y%m%d').astype(int)
    df['maturity_date_key'] = df['maturity_date'].dt.strftime('%Y%m%d').astype(int)
    return df

def transform_payments(df, valid_loan_ids):
    start_time = time.time()
    logger.info("Transforming payments...")
    referal_id_mask = ~df['loan_id'].isin(valid_loan_ids)
    logger.warning(f"Found {referal_id_mask.sum()} rows with invalid loan_id")
    df[referal_id_mask].to_csv(f"{QUARANTINE_DIR}/payments_invalid_loan_id.csv", index=False)
    df = df[~referal_id_mask]
    df['due_date'] = pd.to_datetime(df['due_date'], errors='coerce')
    df['paid_date'] = pd.to_datetime(df['paid_date'], errors='coerce')
    df['amount_paid'] = df['amount_paid'].clip(lower=0) 
    paid_mask = df['paid_date'].notna()
    df.loc[paid_mask,'days_late'] = (df.loc[paid_mask,'paid_date'] - df.loc[paid_mask,'due_date']).dt.days
    df['days_late'] = df['days_late'].clip(lower=0)
    df['days_late'] = df['days_late'].fillna(0).astype(int)
    df=df.reset_index(drop=True)
    logger.info(f"time taken for transforming payments: {time.time() - start_time:.2f} seconds")
    df['due_date_key'] = df['due_date'].dt.strftime('%Y%m%d').astype(int)
    paid_mask = df['paid_date'].notna()
    df['paid_date_key'] = None
    df.loc[paid_mask, 'paid_date_key'] = df.loc[paid_mask, 'paid_date'].dt.strftime('%Y%m%d').astype(int)
    return df

def load(df, table_name):
    start_time = time.time()
    logger.info(f"Loading {len(df)} rows into {table_name}...")
    try:
        import io
        # Write DataFrame to a string buffer as CSV
        buffer = io.StringIO()
        df.to_csv(buffer, index=False, header=False, sep='\t', na_rep='\\N')
        buffer.seek(0)
        
        # Use raw psycopg2 connection for COPY
        raw_conn = engine.raw_connection()
        cursor = raw_conn.cursor()
        cursor.execute(f"TRUNCATE TABLE {table_name} CASCADE")
        columns = ', '.join(df.columns)
        cursor.copy_expert(f"COPY {table_name} ({columns}) FROM STDIN WITH (FORMAT csv, DELIMITER E'\\t', NULL '\\N')", buffer)
        raw_conn.commit()
        cursor.close()
        raw_conn.close()
        
        logger.info(f"Loaded {len(df)} rows into {table_name} in {time.time() - start_time:.2f} seconds")
    except Exception as e:
        logger.error(f"Error loading data into {table_name}: {e}")
        raise e
    
def run_pipeline():
    logger.info("Starting ETL pipeline...")
    start_time = time.time()
    with engine.connect() as conn:
        for table in ['fact_payments', 'fact_loans', 'dim_borrowers']:
            conn.execute(text(f"TRUNCATE TABLE {table} CASCADE"))
        conn.commit()
    logger.info("Truncated existing tables")
    df_borrowers = extract("borrowers_raw.csv")
    df_loans = extract("loans_raw.csv")
    df_payments = extract("payments_raw.csv")

    df_borrowers_clean = transform_borrowers(df_borrowers)

    valid_borrower_ids = df_borrowers_clean['borrower_id'].tolist()
    df_products = extract("products.csv")
    valid_product_codes = df_products['code'].tolist()
    df_loans_clean = transform_loans(df_loans, valid_borrower_ids, valid_product_codes, df_borrowers_clean)

    valid_loan_ids = df_loans_clean['loan_id'].tolist()
    df_payments_clean = transform_payments(df_payments, valid_loan_ids)

    # Select only columns that match database tables
    borrower_cols = ['borrower_key', 'borrower_id', 'full_name', 'age', 'gender',
                     'income_monthly', 'employment_type', 'employer_name', 'bureau_score',
                     'bureau_source', 'risk_category', 'foir', 'scd_start_date', 'scd_end_date', 'is_current']
    load(df_borrowers_clean[borrower_cols], 'dim_borrowers')

    loan_cols = ['loan_id', 'borrower_key', 'product_key', 'geography_key',
                 'disbursement_date_key', 'maturity_date_key', 'application_date',
                 'disbursement_date', 'maturity_date', 'principal_amount', 'interest_rate',
                 'tenure_months', 'emi_amount', 'total_disbursed', 'current_outstanding',
                 'total_paid', 'current_dpd', 'max_dpd_ever', 'dpd_bucket', 'loan_status',
                 'number_of_bounces']
    load(df_loans_clean[loan_cols], 'fact_loans')

    payment_cols = ['payment_id', 'loan_id', 'due_date_key', 'paid_date_key',
                    'emi_number', 'due_date', 'paid_date', 'amount_due', 'amount_paid',
                    'principal_component', 'interest_component', 'penalty_amount',
                    'payment_mode', 'payment_status', 'dpd_at_payment', 'days_late']
    load(df_payments_clean[payment_cols], 'fact_payments')
    logger.info(f"ETL pipeline completed in {time.time() - start_time:.2f} seconds")

if __name__ == "__main__":
    run_pipeline()