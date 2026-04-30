# Secure Banking Transfer and Fund Management System

A full-stack institutional banking application built with **Python (Streamlit)** and **Oracle Database**, developed as part of the Database Management Systems course (UCS310) at Thapar Institute of Engineering and Technology.

---

## Table of Contents

- [Project Overview](#project-overview)
- [System Architecture](#system-architecture)
- [Database Schema](#database-schema)
  - [Entity-Relationship Summary](#entity-relationship-summary)
  - [Table Definitions](#table-definitions)
  - [View](#view)
  - [Normalization](#normalization)
- [PL/SQL Backend](#plsql-backend)
  - [Package: PKG\_BANKING\_SYSTEM](#package-pkg_banking_system)
  - [Stored Function](#stored-function)
  - [Triggers](#triggers)
- [Application Features](#application-features)
  - [Administrator Portal](#administrator-portal)
  - [Customer Portal](#customer-portal)
- [Transaction Control and Concurrency](#transaction-control-and-concurrency)
- [Security Model](#security-model)
- [Technology Stack](#technology-stack)
- [Setup and Installation](#setup-and-installation)
- [Project Team](#project-team)

---

## Project Overview

DS BANK is a database-driven banking system that demonstrates the practical application of relational database concepts including normalized schema design, PL/SQL procedural logic, trigger-based automation, cursor-driven batch processing, and role-based access control. The system supports multi-account customer portfolios, real-time fund transfers with ACID compliance, automated audit logging, batch interest processing, and PDF statement generation.

---

## System Architecture

```
+---------------------+          +-------------------------+
|   Streamlit UI      |          |   Oracle Database (XE)  |
|   (Frontend)        |  <---->  |                         |
|                     |          |   Tables:               |
|  - Login Page       |   SQL    |     Customer            |
|  - Admin Dashboard  |   +      |     Account             |
|  - Customer Portal  |  PL/SQL  |     Transaction         |
|  - Transfer Engine  |          |     Audit_Log           |
|  - PDF Generator    |          |     App_Users           |
|  - Analytics Panel  |          |                         |
+---------------------+          |   Views:                |
                                 |     v_account_details   |
                                 |                         |
                                 |   Package:              |
                                 |     PKG_BANKING_SYSTEM  |
                                 |                         |
                                 |   Triggers:             |
                                 |     trg_transaction_    |
                                 |       audit             |
                                 |     trg_account_        |
                                 |       deposit_sync      |
                                 |     trg_user_login_     |
                                 |       update            |
                                 +-------------------------+
```

The application follows a two-tier architecture. The Streamlit frontend communicates directly with Oracle Database through the `oracledb` Python driver. All business logic for critical operations (fund transfers, interest processing) resides in PL/SQL packages on the database server, ensuring atomicity and data integrity independent of the application layer.

---

## Database Schema

### Entity-Relationship Summary

```
Customer (1) ----< (M) Account
Customer (1) ----< (M) App_Users
Account  (1) ----< (M) Transaction (as from_account)
Account  (1) ----< (M) Transaction (as to_account)
Transaction (1) ----< (M) Audit_Log
```

### Table Definitions

#### 1. Customer

Stores personal information for all bank clients. Acts as the central entity in the schema.

| Column         | Type          | Constraints                                              |
|----------------|---------------|----------------------------------------------------------|
| customer_id    | NUMBER        | Primary Key, Auto-generated Identity                     |
| name           | VARCHAR2(100) | NOT NULL                                                 |
| address        | VARCHAR2(255) |                                                          |
| contact_number | VARCHAR2(10)  | UNIQUE, CHECK (10-digit numeric via REGEXP_LIKE)         |
| email          | VARCHAR2(100) | UNIQUE, NOT NULL, CHECK (valid email format via REGEXP_LIKE) |

#### 2. Account

Represents bank accounts. Each customer may hold one Savings and one Current account (enforced by a composite unique constraint).

| Column       | Type          | Constraints                                                |
|--------------|---------------|------------------------------------------------------------|
| account_no   | NUMBER(12)    | Primary Key, Auto-generated Identity (starts at 1011)      |
| customer_id  | NUMBER        | NOT NULL, Foreign Key to Customer (ON DELETE CASCADE)      |
| account_type | VARCHAR2(20)  | NOT NULL, CHECK (IN 'Savings', 'Current', 'System')       |
| balance      | NUMBER(15,2)  | DEFAULT 0, CHECK (balance >= 0)                           |
|              |               | UNIQUE (customer_id, account_type) -- one of each per customer |

A special system account (account_no = 1000) with type "System" serves as the reserve account for interest disbursements and initial deposit tracking.

#### 3. Transaction

Immutable ledger recording every fund movement in the system.

| Column           | Type          | Constraints                                          |
|------------------|---------------|------------------------------------------------------|
| transaction_id   | NUMBER        | Primary Key, Auto-generated Identity                 |
| from_account     | NUMBER(12)    | NOT NULL, Foreign Key to Account (ON DELETE CASCADE)  |
| to_account       | NUMBER(12)    | NOT NULL, Foreign Key to Account (ON DELETE CASCADE)  |
| amount           | NUMBER(15,2)  | NOT NULL, CHECK (amount > 0)                         |
| transaction_date | TIMESTAMP     | DEFAULT CURRENT_TIMESTAMP                            |
|                  |               | CHECK (from_account <> to_account) -- no self-transfers |

#### 4. Audit_Log

Automated shadow log for compliance and traceability. Populated exclusively by database triggers, never by application code.

| Column         | Type         | Constraints                                                |
|----------------|--------------|------------------------------------------------------------|
| log_id         | NUMBER       | Primary Key, Auto-generated Identity                       |
| transaction_id | NUMBER       | Foreign Key to Transaction (ON DELETE SET NULL)             |
| action_type    | VARCHAR2(50) |                                                            |
| log_timestamp  | TIMESTAMP    | DEFAULT CURRENT_TIMESTAMP                                  |

#### 5. App_Users

Authentication and authorization table. Passwords are stored as SHA-256 hashes. The `customer_id` column links customer-role users to their banking profile; administrator accounts have this field set to NULL.

| Column        | Type          | Constraints                                          |
|---------------|---------------|------------------------------------------------------|
| user_id       | NUMBER        | Primary Key, Auto-generated Identity                 |
| username      | VARCHAR2(50)  | UNIQUE, NOT NULL                                     |
| password_hash | VARCHAR2(256) | NOT NULL                                             |
| role          | VARCHAR2(20)  | DEFAULT 'Staff'                                      |
| customer_id   | NUMBER        | Foreign Key to Customer (ON DELETE CASCADE), nullable |
| last_login    | TIMESTAMP     |                                                      |

### View

#### v_account_details

A denormalized view joining Account and Customer to provide human-readable account listings without violating the normalized table design.

```sql
CREATE OR REPLACE VIEW v_account_details AS
SELECT a.account_no, a.customer_id, c.name AS customer_name,
       a.account_type, a.balance
FROM Account a
JOIN Customer c ON a.customer_id = c.customer_id;
```

### Normalization

The schema is normalized to Third Normal Form (3NF):

- **1NF**: All columns contain atomic values. No repeating groups exist.
- **2NF**: Every non-key attribute is fully functionally dependent on the entire primary key (all tables use single-column identity keys).
- **3NF**: No transitive dependencies exist. Customer name is accessed through a join (or the view) rather than being stored redundantly in the Account table.

---

## PL/SQL Backend

### Package: PKG_BANKING_SYSTEM

All critical banking operations are encapsulated in a single PL/SQL package, providing a clean procedural interface that the application calls via `cursor.callproc()`.

#### Procedure: Transfer_Funds

Performs an atomic fund transfer between two accounts.

```sql
PROCEDURE Transfer_Funds(
    p_sender_acc   IN NUMBER,
    p_receiver_acc IN NUMBER,
    p_amount       IN NUMBER
)
```

**Mechanism:**
1. Sets a `SAVEPOINT` before any modifications.
2. Validates the transfer amount (must be positive).
3. Acquires a row-level lock on the sender account using `SELECT ... FOR UPDATE` to prevent concurrent overdrafts.
4. Verifies sufficient balance.
5. Debits the sender, credits the receiver, and inserts a Transaction record.
6. On any failure, rolls back to the savepoint and raises an application error.

#### Procedure: Process_Interest_Payout

Batch-processes interest for all Savings accounts using an explicit cursor.

```sql
PROCEDURE Process_Interest_Payout(p_rate IN NUMBER DEFAULT 0.04)
```

**Mechanism:**
1. Declares `CURSOR c_savings` to iterate over all Savings accounts.
2. For each account, computes interest as `balance * p_rate`.
3. Updates the account balance and records the interest as a transaction from the system reserve account (1000).

#### Procedure: Generate_Daily_Report

Inserts a reconciliation entry into the Audit_Log for administrative record-keeping.

### Stored Function

#### fn_get_account_balance

Returns the current balance for a given account number. Returns -1 if the account does not exist.

```sql
FUNCTION fn_get_account_balance(p_account_no IN NUMBER) RETURN NUMBER
```

Used by the customer dashboard to retrieve balance through a PL/SQL function call rather than a direct table query, demonstrating function-based data access.

### Triggers

#### trg_transaction_audit (AFTER INSERT on Transaction)

Automatically creates an audit trail entry every time a transaction is recorded. This ensures that no transaction can exist without a corresponding audit log entry, regardless of whether the transaction was initiated from the UI or directly in SQL.

#### trg_account_deposit_sync (AFTER INSERT on Account)

When a new account is created with a non-zero opening balance, this trigger automatically generates a transaction record showing a deposit from the system reserve account (1000) to the new account. This maintains ledger completeness.

**Condition:** Fires only when `NEW.balance > 0 AND NEW.account_no <> 1000`.

#### trg_user_login_update (BEFORE UPDATE on App_Users)

Automatically sets the `last_login` field to `SYSTIMESTAMP` whenever the column is updated, ensuring server-side timestamp consistency regardless of client timezone.

---

## Application Features

### Administrator Portal

| Module     | Description                                                                 |
|------------|-----------------------------------------------------------------------------|
| Dashboard  | Displays total bank liquidity, active portfolios, customer count, and transaction volume. Includes asset distribution charts and recent transaction feed. |
| Customers  | Full client registry with search, new customer registration (with auto-generated login credentials), and top asset holders ranking. |
| Accounts   | Account inventory with search, new account creation (with duplicate type validation), and institutional statement generation (PDF download and in-browser preview). |
| Transfers  | Fund transfer interface with real-time balance display and confirmation dialog. Calls `PKG_BANKING_SYSTEM.Transfer_Funds`. |
| History    | Complete transaction ledger and audit log viewer. Includes system controls for interest processing (`Process_Interest_Payout`) and report generation (`Generate_Daily_Report`). Database architecture documentation. |
| Analytics  | Account type distribution (pie chart), geographic client density (bar chart), active account analysis, and system health metrics. |

### Customer Portal

| Module       | Description                                                              |
|--------------|--------------------------------------------------------------------------|
| My Account   | Multi-account portfolio view with account switching, balance display (via `fn_get_account_balance`), asset mix visualization, transaction history, and PDF statement generation. |
| Send Money   | Transfer interface restricted to the customer's own accounts as source. Destination can be any account in the system. |
| History      | Filtered transaction ledger per account.                                 |

---

## Transaction Control and Concurrency

Fund transfers use the following safeguards:

- **SAVEPOINT/ROLLBACK**: Every transfer sets a savepoint. On failure, the transaction is rolled back to that point, preventing partial updates.
- **SELECT ... FOR UPDATE**: The sender's row is locked before reading the balance, preventing race conditions in concurrent transfer scenarios.
- **CHECK constraints**: Database-level enforcement of non-negative balances (`balance >= 0`), positive transfer amounts (`amount > 0`), and no self-transfers (`from_account <> to_account`).
- **Trigger-based audit**: The `trg_transaction_audit` trigger guarantees an audit record exists for every transaction, independent of application logic.

---

## Security Model

- **Password Hashing**: All passwords are stored as SHA-256 hashes. Plaintext passwords never reach the database.
- **Role-Based Access**: The application checks the `role` column from `App_Users` to determine which portal (Administrator or Customer) to render.
- **Session Management**: Authentication state is maintained in Streamlit session state. Session termination clears all stored data.
- **Auto-Generated Credentials**: When an administrator registers a new customer, the system generates a username (derived from the customer name and ID) and a cryptographically random password using Python's `secrets` module. Credentials are displayed once and not stored in plaintext.

---

## Technology Stack

| Layer        | Technology                                    |
|--------------|-----------------------------------------------|
| Frontend     | Python 3.14, Streamlit                        |
| Database     | Oracle Database XE                            |
| DB Driver    | python-oracledb                               |
| Charting     | Plotly Express                                |
| PDF Engine   | ReportLab                                     |
| Auth Hashing | hashlib (SHA-256)                             |

---

## Setup and Installation

### Prerequisites

- Python 3.10 or higher
- Oracle Database XE (with a running listener on `localhost:1521/xe`)

### Steps

1. **Clone the repository**
   ```bash
   git clone git@github.com:dsingla3be24/securebanking.git
   cd securebanking
   ```

2. **Create and activate a virtual environment**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install streamlit oracledb reportlab plotly pandas pillow
   ```

4. **Initialize the database**

   Connect to Oracle SQL*Plus (or SQL Developer) as SYSTEM and execute the schema script:
   ```bash
   sqlplus system/yourpassword@localhost:1521/xe @script.sql
   ```

5. **Run the application**
   ```bash
   .venv/bin/streamlit run app.py
   ```

6. **Login**

   Default administrator credentials: `admin` / `admin123`

---

## Project Team

| Name          | Roll Number  | Institution                                     |
|---------------|--------------|--------------------------------------------------|
| Dhruv Singla  | 1024170434   | Thapar Institute of Engineering and Technology   |
| Srishti       | 1024170451   | Thapar Institute of Engineering and Technology   |

**Course**: Database Management Systems (UCS310)
**Submitted to**: Ms. Amrita Dahiya, Department of Computer Science and Engineering
