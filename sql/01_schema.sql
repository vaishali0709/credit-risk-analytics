-- MySQL 8+ | This schema is intentionally scoped to the UCI source variables.
-- Run in MySQL Workbench before load_mysql.py.
CREATE DATABASE IF NOT EXISTS credit_risk_analytics CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE credit_risk_analytics;

CREATE TABLE IF NOT EXISTS raw_credit_clients (
  client_id INT PRIMARY KEY,
  credit_limit_ntd BIGINT NOT NULL,
  sex_code TINYINT NOT NULL,
  education_code TINYINT NOT NULL,
  marriage_code TINYINT NOT NULL,
  age_years SMALLINT NOT NULL,
  pay_0 SMALLINT NOT NULL, pay_2 SMALLINT NOT NULL, pay_3 SMALLINT NOT NULL,
  pay_4 SMALLINT NOT NULL, pay_5 SMALLINT NOT NULL, pay_6 SMALLINT NOT NULL,
  bill_amt1 BIGINT NOT NULL, bill_amt2 BIGINT NOT NULL, bill_amt3 BIGINT NOT NULL,
  bill_amt4 BIGINT NOT NULL, bill_amt5 BIGINT NOT NULL, bill_amt6 BIGINT NOT NULL,
  pay_amt1 BIGINT NOT NULL, pay_amt2 BIGINT NOT NULL, pay_amt3 BIGINT NOT NULL,
  pay_amt4 BIGINT NOT NULL, pay_amt5 BIGINT NOT NULL, pay_amt6 BIGINT NOT NULL,
  default_next_month TINYINT NOT NULL,
  CONSTRAINT ck_raw_limit CHECK (credit_limit_ntd > 0),
  CONSTRAINT ck_raw_default CHECK (default_next_month IN (0,1))
);
CREATE TABLE IF NOT EXISTS customers (
  client_id INT PRIMARY KEY,
  credit_limit_ntd BIGINT NOT NULL,
  sex_code TINYINT NOT NULL,
  education_code TINYINT NOT NULL,
  marriage_code TINYINT NOT NULL,
  age_years SMALLINT NOT NULL,
  CONSTRAINT fk_customer_raw FOREIGN KEY (client_id) REFERENCES raw_credit_clients(client_id)
);
CREATE TABLE IF NOT EXISTS repayment_status (
  client_id INT NOT NULL,
  month_slot TINYINT NOT NULL,
  observation_month DATE NOT NULL,
  status_code SMALLINT NOT NULL,
  PRIMARY KEY (client_id, month_slot),
  INDEX ix_status_month_code (observation_month, status_code),
  CONSTRAINT fk_status_customer FOREIGN KEY (client_id) REFERENCES customers(client_id),
  CONSTRAINT ck_status_slot CHECK (month_slot BETWEEN 1 AND 6)
);
CREATE TABLE IF NOT EXISTS bill_statements (
  client_id INT NOT NULL,
  month_slot TINYINT NOT NULL,
  observation_month DATE NOT NULL,
  bill_amount_ntd BIGINT NOT NULL,
  PRIMARY KEY (client_id, month_slot),
  CONSTRAINT fk_bill_customer FOREIGN KEY (client_id) REFERENCES customers(client_id),
  CONSTRAINT ck_bill_slot CHECK (month_slot BETWEEN 1 AND 6)
);
CREATE TABLE IF NOT EXISTS payments (
  client_id INT NOT NULL,
  month_slot TINYINT NOT NULL,
  observation_month DATE NOT NULL,
  previous_payment_ntd BIGINT NOT NULL,
  PRIMARY KEY (client_id, month_slot),
  CONSTRAINT fk_payment_customer FOREIGN KEY (client_id) REFERENCES customers(client_id),
  CONSTRAINT ck_payment_slot CHECK (month_slot BETWEEN 1 AND 6)
);
CREATE TABLE IF NOT EXISTS default_outcomes (
  client_id INT PRIMARY KEY,
  outcome_month DATE NOT NULL,
  default_next_month TINYINT NOT NULL,
  INDEX ix_default_outcome (default_next_month),
  CONSTRAINT ck_default_flag CHECK (default_next_month IN (0,1)),
  CONSTRAINT fk_default_customer FOREIGN KEY (client_id) REFERENCES customers(client_id)
);
