
# International Debt Analysis System

## 1. Project Overview

The International Debt Analysis System is a data analytics project developed using Python, SQL, and Streamlit.

The project analyzes international debt statistics from the World Bank dataset. It helps explore debt observations across countries, indicators, counterpart areas, and years through SQL queries and an interactive dashboard.

## 2. Objectives

- Analyze international debt data.
- Explore debt statistics across countries and years.
- Identify debt indicators and their values.
- Perform data cleaning and transformation using Python.
- Store and analyze data using MySQL.
- Create an interactive dashboard for visualization.

## 3. Dataset Details

**Dataset:** World Bank International Debt Statistics

**Source:** World Bank Data Catalog

**Dataset file:** `IDS_CSV_long.csv`

The imported dataset contains:

- 2,647,628 records
- 134 countries and areas
- 577 indicators
- Year range: 1970–2033

Note: The year range is based on the imported data and should be validated before interpreting future-year observations. The 134 entities may include regional and income-group aggregates, not only sovereign countries.

## 4. Technologies Used

- Python
- Pandas
- NumPy
- MySQL
- MySQL Workbench
- Streamlit
- Plotly
- Visual Studio Code

## 5. Project Structure

```text
International_Debt_Analysis/
│
├── app.py
├── process_world_bank.py
├── world_bank_analysis.sql
├── IDS_CSV_long.csv
├── international_debt.csv
├── requirements.txt
├── README.md
└── EDA_Report.docx
```

## 6. Data Processing

Python is used to:

- Read the World Bank CSV dataset.
- Identify country, country code, year, and indicator columns.
- Transform the dataset into a structured format.
- Handle missing values.
- Prepare the processed data for MySQL insertion.

The processing script is:

`process_world_bank.py`

## 7. Database Details

**Database Name:** `world_bank_debt_db`

**Table Name:** `debt_observations`

The table stores:

- Country name
- Country code
- Counterpart area
- Counterpart code
- Year
- Indicator name
- Debt value

## 8. SQL Analysis

SQL queries are used to perform:

- Total record analysis
- Country-wise analysis
- Indicator-wise analysis
- Year-wise analysis
- Top country analysis
- Debt comparison
- Common Table Expressions (CTEs)
- Window functions
- Ranking analysis
- Views and aggregation

SQL script:

`world_bank_analysis.sql`

## 9. Interactive Dashboard

The dashboard is developed using Streamlit and Plotly.

Dashboard features:

- MySQL database connection
- Indicator selection
- Counterpart area selection
- Year selection
- Country multi-selection
- Total records and debt value metrics
- Country-wise debt visualization
- Top 10 country analysis
- Historical trend visualization
- Pie chart
- Data table
- CSV download option

Main application:

`app.py`

## 10. Installation

Install the required Python packages:

```bash
python -m pip install -r requirements.txt
```

## 11. Run the Application

Start the Streamlit dashboard:

```bash
streamlit run app.py
```

The dashboard will open in the browser at:

`http://localhost:8501`

## 12. Database Configuration

The application connects to MySQL using:

- Host: localhost
- Username: root
- Database: world_bank_debt_db

Enter the MySQL password in the dashboard sidebar when connecting.

## 13. Limitations

- Some countries may not have data for every indicator and year.
- Missing values are present in the original dataset.
- Regional and income-group aggregates should be distinguished from individual countries.
- Future-year observations require validation.
- The analysis depends on the availability and quality of the source data.

## 14. Conclusion

The International Debt Analysis System demonstrates how Python, SQL, and data visualization tools can be integrated to process and analyze large-scale international debt data.

The project provides an interactive way to explore debt observations across countries, indicators, and years.

## 15. Future Enhancements

- Add more advanced statistical analysis.
- Improve dashboard filtering and visualization.
- Integrate regularly updated World Bank datasets.
- Add forecasting and machine learning capabilities.
- Improve data validation and reporting.
