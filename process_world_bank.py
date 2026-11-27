
import os
import getpass
import pandas as pd
import mysql.connector
from mysql.connector import Error

# --------------------------------------------------
# 1. FILE SETTINGS
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(BASE_DIR, "IDS_CSV_long.csv")

DATABASE = "world_bank_debt_db"
TABLE = "debt_observations"

CHUNK_SIZE = 300
BATCH_SIZE = 1000

# --------------------------------------------------
# 2. CHECK CSV FILE
# --------------------------------------------------

if not os.path.exists(CSV_FILE):
    raise FileNotFoundError(
        "IDS_CSV_long.csv not found. "
        "Keep the CSV file inside the project folder."
    )

print("\nWorld Bank International Debt Analysis")
print("--------------------------------------")
print("Reading dataset...")

# Identify columns from the CSV header
sample = pd.read_csv(CSV_FILE, nrows=5, low_memory=False)
sample.columns = sample.columns.str.strip()

def find_column(possible_names, columns):
    lookup = {str(c).strip().lower(): c for c in columns}
    for name in possible_names:
        if name.lower() in lookup:
            return lookup[name.lower()]
    return None

country_col = find_column(
    ["Country", "Country Name", "CountryName"], sample.columns
)
country_code_col = find_column(
    ["CountryCode", "Country Code", "Country Code"], sample.columns
)
counterpart_col = find_column(
    ["CounterpartAreaName", "Counterpart Area Name"],
    sample.columns
)
counterpart_code_col = find_column(
    ["CounterpartAreaCode", "Counterpart Area Code"],
    sample.columns
)
year_col = find_column(["Year", "Time"], sample.columns)

required = {
    "Country": country_col,
    "Country code": country_code_col,
    "Year": year_col
}

missing = [name for name, col in required.items() if col is None]

if missing:
    raise ValueError(
        "Required columns not found: "
        + ", ".join(missing)
        + "\nCSV columns found: "
        + ", ".join(map(str, sample.columns))
    )

id_columns = [
    country_col,
    country_code_col,
    year_col
]

if counterpart_col:
    id_columns.append(counterpart_col)

if counterpart_code_col:
    id_columns.append(counterpart_code_col)

indicator_columns = [
    col for col in sample.columns if col not in id_columns
]

if not indicator_columns:
    raise ValueError("No indicator columns found in the CSV.")

print("Country column:", country_col)
print("Year column:", year_col)
print("Indicator columns detected:", len(indicator_columns))

# --------------------------------------------------
# 3. MYSQL CONNECTION
# --------------------------------------------------

mysql_host = input("\nMySQL Host (default localhost): ").strip() or "localhost"
mysql_user = input("MySQL Username (default root): ").strip() or "root"
mysql_password = getpass.getpass("Enter MySQL Password: ")

connection = None
cursor = None

try:
    connection = mysql.connector.connect(
        host=mysql_host,
        user=mysql_user,
        password=mysql_password
    )

    cursor = connection.cursor()

    # --------------------------------------------------
    # 4. CREATE DATABASE AND TABLE
    # --------------------------------------------------

    cursor.execute(
        f"CREATE DATABASE IF NOT EXISTS `{DATABASE}`"
    )
    cursor.execute(f"USE `{DATABASE}`")

    cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS `{TABLE}` (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            country_name VARCHAR(200),
            country_code VARCHAR(20),
            counterpart_area VARCHAR(200),
            counterpart_code VARCHAR(20),
            year INT,
            indicator_name VARCHAR(500),
            debt_value DOUBLE,
            UNIQUE KEY unique_observation (
                country_code,
                counterpart_code,
                year,
                indicator_name
            ),
            INDEX idx_country (country_code),
            INDEX idx_year (year),
            INDEX idx_indicator (indicator_name)
        )
    """)

    connection.commit()

    # --------------------------------------------------
    # 5. READ, CLEAN AND TRANSFORM DATA
    # --------------------------------------------------

    print("\nProcessing World Bank data...")

    total_inserted = 0
    total_skipped = 0

    insert_query = f"""
        INSERT IGNORE INTO `{TABLE}` (
            country_name,
            country_code,
            counterpart_area,
            counterpart_code,
            year,
            indicator_name,
            debt_value
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """

    chunks = pd.read_csv(
        CSV_FILE,
        chunksize=CHUNK_SIZE,
        low_memory=False
    )

    for chunk_number, chunk in enumerate(chunks, start=1):

        chunk.columns = chunk.columns.str.strip()

        # Clean country and code fields
        chunk[country_col] = chunk[country_col].astype("string").str.strip()
        chunk[country_code_col] = (
            chunk[country_code_col].astype("string").str.strip()
        )

        # Clean year
        chunk[year_col] = pd.to_numeric(
            chunk[year_col], errors="coerce"
        )

        # Convert wide format into long format
        data = chunk.melt(
            id_vars=id_columns,
            value_vars=indicator_columns,
            var_name="indicator_name",
            value_name="debt_value"
        )

        # Convert values to numeric
        data["debt_value"] = pd.to_numeric(
            data["debt_value"], errors="coerce"
        )

        # Remove missing and invalid records
        data = data.dropna(
            subset=[
                country_col,
                country_code_col,
                year_col,
                "indicator_name",
                "debt_value"
            ]
        )

        data = data[
            (data["country_name"] if "country_name" in data.columns
             else data[country_col]).astype(str).str.strip() != ""
        ]

        data = data[
            data[country_code_col].astype(str).str.strip() != ""
        ]

        data["year"] = data[year_col].astype(int)

        if counterpart_col:
            data["counterpart_area"] = (
                data[counterpart_col].fillna("").astype(str).str.strip()
            )
        else:
            data["counterpart_area"] = ""

        if counterpart_code_col:
            data["counterpart_code"] = (
                data[counterpart_code_col].fillna("").astype(str).str.strip()
            )
        else:
            data["counterpart_code"] = ""

        data["country_name"] = (
            data[country_col].astype(str).str.strip()
        )
        data["country_code"] = (
            data[country_code_col].astype(str).str.strip()
        )

        data["indicator_name"] = (
            data["indicator_name"].astype(str).str.strip()
        )

        # Prepare MySQL rows
        rows = list(
            data[
                [
                    "country_name",
                    "country_code",
                    "counterpart_area",
                    "counterpart_code",
                    "year",
                    "indicator_name",
                    "debt_value"
                ]
            ].itertuples(index=False, name=None)
        )

        # Insert in batches
        for start in range(0, len(rows), BATCH_SIZE):
            batch = rows[start:start + BATCH_SIZE]
            cursor.executemany(insert_query, batch)
            connection.commit()
            total_inserted += cursor.rowcount

        total_skipped += len(rows) - max(cursor.rowcount, 0)

        print(
            f"Chunk {chunk_number} completed | "
            f"Valid records: {len(rows)}"
        )

    # --------------------------------------------------
    # 6. VERIFY MYSQL DATA
    # --------------------------------------------------

    cursor.execute(f"SELECT COUNT(*) FROM `{TABLE}`")
    total_records = cursor.fetchone()[0]

    cursor.execute(
        f"SELECT COUNT(DISTINCT country_code) FROM `{TABLE}`"
    )
    total_countries = cursor.fetchone()[0]

    cursor.execute(
        f"SELECT COUNT(DISTINCT indicator_name) FROM `{TABLE}`"
    )
    total_indicators = cursor.fetchone()[0]

    cursor.execute(
        f"SELECT MIN(year), MAX(year) FROM `{TABLE}`"
    )
    year_range = cursor.fetchone()

    print("\n--------------------------------------")
    print("WORLD BANK DATA IMPORT COMPLETED")
    print("--------------------------------------")
    print("Database:", DATABASE)
    print("Table:", TABLE)
    print("Total records in MySQL:", total_records)
    print("Total countries:", total_countries)
    print("Total indicators:", total_indicators)
    print("Year range:", year_range[0], "-", year_range[1])
    print("--------------------------------------")

except Error as error:
    print("\nMySQL Error:", error)

except Exception as error:
    print("\nProcessing Error:", error)

finally:
    if cursor is not None:
        cursor.close()

    if connection is not None and connection.is_connected():
        connection.close()

    print("\nProcess finished.")
