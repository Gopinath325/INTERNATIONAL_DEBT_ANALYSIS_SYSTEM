
import streamlit as st
import pandas as pd
import plotly.express as px
import mysql.connector

# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="International Debt Analysis",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 International Debt Analysis System")
st.subheader("World Bank International Debt Statistics")
st.markdown("---")

# --------------------------------------------------
# 2. DATABASE CONNECTION
# --------------------------------------------------

st.sidebar.header("MySQL Connection")

host = st.sidebar.text_input("Host", "localhost")
user = st.sidebar.text_input("Username", "root")
password = st.sidebar.text_input(
    "MySQL Password",
    type="password"
)

database = "world_bank_debt_db"


def get_connection():
    return mysql.connector.connect(
        host=host,
        user=user,
        password=password,
        database=database
    )


def read_query(query, params=None):
    connection = get_connection()
    try:
        return pd.read_sql(query, connection, params=params)
    finally:
        connection.close()


# --------------------------------------------------
# 3. LOAD FILTER OPTIONS
# --------------------------------------------------

@st.cache_data(ttl=300)
def load_filter_options(_host, _user, _password):

    connection = mysql.connector.connect(
        host=_host,
        user=_user,
        password=_password,
        database=database
    )

    try:
        indicators = pd.read_sql(
            """
            SELECT DISTINCT indicator_name
            FROM debt_observations
            WHERE indicator_name IS NOT NULL
            ORDER BY indicator_name
            """,
            connection
        )

        years = pd.read_sql(
            """
            SELECT DISTINCT year
            FROM debt_observations
            WHERE year IS NOT NULL
            ORDER BY year
            """,
            connection
        )

        counterparts = pd.read_sql(
            """
            SELECT DISTINCT counterpart_area
            FROM debt_observations
            WHERE counterpart_area IS NOT NULL
              AND counterpart_area <> ''
            ORDER BY counterpart_area
            """,
            connection
        )

        countries = pd.read_sql(
            """
            SELECT DISTINCT country_name
            FROM debt_observations
            WHERE country_name IS NOT NULL
            ORDER BY country_name
            """,
            connection
        )

        return (
            indicators["indicator_name"].tolist(),
            years["year"].astype(int).tolist(),
            counterparts["counterpart_area"].tolist(),
            countries["country_name"].tolist()
        )

    finally:
        connection.close()


# --------------------------------------------------
# 4. CONNECT BUTTON
# --------------------------------------------------

if "connected" not in st.session_state:
    st.session_state.connected = False

if st.sidebar.button("Connect to World Bank Database"):

    if not password:
        st.sidebar.error("Please enter your MySQL password.")

    else:
        try:
            get_connection().close()
            st.session_state.connected = True
            st.cache_data.clear()
            st.sidebar.success("Database connected!")

        except Exception as error:
            st.session_state.connected = False
            st.sidebar.error(f"Connection failed: {error}")


# --------------------------------------------------
# 5. MAIN DASHBOARD
# --------------------------------------------------

if st.session_state.connected:

    try:

        indicators, years, counterparts, countries = (
            load_filter_options(host, user, password)
        )

        if not indicators or not years or not countries:
            st.warning("No usable records found in the database.")

        else:

            st.sidebar.markdown("---")
            st.sidebar.header("Dashboard Filters")

            # Indicator filter
            selected_indicator = st.sidebar.selectbox(
                "Select Debt Indicator",
                indicators
            )

            # Counterpart filter
            default_counterpart = (
                "World" if "World" in counterparts
                else counterparts[0] if counterparts
                else None
            )

            if counterparts:
                selected_counterpart = st.sidebar.selectbox(
                    "Select Counterpart Area",
                    counterparts,
                    index=counterparts.index(default_counterpart)
                )
            else:
                selected_counterpart = ""

            # Year filter
            available_years = sorted(years)

            past_years = [
                year for year in available_years
                if year <= pd.Timestamp.now().year
            ]

            default_year = (
                max(past_years) if past_years
                else max(available_years)
            )

            selected_year = st.sidebar.selectbox(
                "Select Year",
                available_years,
                index=available_years.index(default_year)
            )

            # Country filter
            selected_countries = st.sidebar.multiselect(
                "Select Countries",
                countries,
                default=countries
            )

            if not selected_countries:
                st.warning("Please select at least one country.")

            else:

                # --------------------------------------------------
                # 6. LOAD SELECTED DATA
                # --------------------------------------------------

                placeholders = ",".join(
                    ["%s"] * len(selected_countries)
                )

                query = f"""
                    SELECT
                        country_name AS country,
                        country_code,
                        counterpart_area,
                        year,
                        indicator_name AS indicator,
                        debt_value
                    FROM debt_observations
                    WHERE indicator_name = %s
                      AND counterpart_area = %s
                      AND year = %s
                      AND country_name IN ({placeholders})
                """

                params = [
                    selected_indicator,
                    selected_counterpart,
                    selected_year
                ] + selected_countries

                df = read_query(query, params)

                if df.empty:
                    st.warning(
                        "No data available for the selected filters."
                    )

                else:

                    df["debt_value"] = pd.to_numeric(
                        df["debt_value"],
                        errors="coerce"
                    )

                    df = df.dropna(subset=["debt_value"])

                    st.success(
                        "World Bank Database Connected Successfully!"
                    )

                    # --------------------------------------------------
                    # 7. KEY METRICS
                    # --------------------------------------------------

                    total_value = df["debt_value"].sum()
                    country_count = df["country"].nunique()
                    record_count = len(df)

                    st.caption(
                        f"Indicator: {selected_indicator} | "
                        f"Counterpart: {selected_counterpart} | "
                        f"Year: {selected_year}"
                    )

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Selected Indicator Total",
                        f"{total_value:,.2f}"
                    )

                    col2.metric(
                        "Countries",
                        country_count
                    )

                    col3.metric(
                        "Records",
                        f"{record_count:,}"
                    )

                    st.markdown("---")

                    # --------------------------------------------------
                    # 8. COUNTRY-WISE DEBT ANALYSIS
                    # --------------------------------------------------

                    st.header("📊 Country-wise Debt Analysis")

                    country_debt = (
                        df.groupby(
                            "country",
                            as_index=False
                        )["debt_value"]
                        .sum()
                        .sort_values(
                            "debt_value",
                            ascending=False
                        )
                    )

                    fig1 = px.bar(
                        country_debt.head(20),
                        x="country",
                        y="debt_value",
                        title="Top 20 Countries",
                        color="debt_value",
                        text_auto=".2s",
                        labels={
                            "country": "Country",
                            "debt_value": "Debt Value"
                        }
                    )

                    fig1.update_layout(
                        xaxis_tickangle=-45
                    )

                    st.plotly_chart(
                        fig1,
                        use_container_width=True
                    )

                    # --------------------------------------------------
                    # 9. TOP 10 COUNTRIES
                    # --------------------------------------------------

                    st.header("🏆 Top 10 Countries")

                    top10 = country_debt.head(10).copy()

                    top10.index = range(1, len(top10) + 1)

                    st.dataframe(
                        top10,
                        use_container_width=True
                    )

                    # --------------------------------------------------
                    # 10. YEAR-WISE TREND
                    # --------------------------------------------------

                    st.header("📈 Historical Debt Trend")

                    trend_query = f"""
                        SELECT
                            year,
                            SUM(debt_value) AS total_value
                        FROM debt_observations
                        WHERE indicator_name = %s
                          AND counterpart_area = %s
                          AND country_name IN ({placeholders})
                          AND year <= %s
                        GROUP BY year
                        ORDER BY year
                    """

                    trend_params = [
                        selected_indicator,
                        selected_counterpart
                    ] + selected_countries + [selected_year]

                    trend_df = read_query(
                        trend_query,
                        trend_params
                    )

                    if not trend_df.empty:

                        fig2 = px.line(
                            trend_df,
                            x="year",
                            y="total_value",
                            markers=True,
                            title="Year-wise Debt Trend",
                            labels={
                                "year": "Year",
                                "total_value": "Debt Value"
                            }
                        )

                        st.plotly_chart(
                            fig2,
                            use_container_width=True
                        )

                    # --------------------------------------------------
                    # 11. DEBT DISTRIBUTION
                    # --------------------------------------------------

                    st.header("🥧 Country Debt Distribution")

                    pie_df = country_debt.head(10)

                    fig3 = px.pie(
                        pie_df,
                        names="country",
                        values="debt_value",
                        title="Top 10 Country Share",
                        hole=0.4
                    )

                    st.plotly_chart(
                        fig3,
                        use_container_width=True
                    )

                    # --------------------------------------------------
                    # 12. DATA TABLE
                    # --------------------------------------------------

                    st.header("📋 International Debt Records")

                    st.dataframe(
                        df,
                        use_container_width=True,
                        hide_index=True
                    )

                    # --------------------------------------------------
                    # 13. DOWNLOAD CSV
                    # --------------------------------------------------

                    csv_data = df.to_csv(
                        index=False
                    ).encode("utf-8")

                    st.download_button(
                        label="Download Selected Data CSV",
                        data=csv_data,
                        file_name="world_bank_debt_analysis.csv",
                        mime="text/csv"
                    )

                    st.success(
                        "Dashboard Loaded Successfully!"
                    )

    except Exception as error:

        st.error(f"Dashboard Error: {error}")

        st.info(
            "Check MySQL connection, password, "
            "database and table."
        )

else:

    st.info(
        "Enter your MySQL password in the sidebar "
        "and click Connect to World Bank Database."
    )

# --------------------------------------------------
# 14. FOOTER
# --------------------------------------------------

st.markdown("---")

st.caption(
    "International Debt Analysis System | "
    "Python | MySQL | Streamlit | World Bank Data"
)
