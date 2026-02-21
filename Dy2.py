import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

print("---- DAY 2: COHORT CHURN ANALYSIS ----")

# File path
file_path = r"C:\Users\homav\churn_project\gourmet_gear_box_dataset.xlsx"

# Load Customers sheet only (since cohort is based on join date)
customers_df = pd.read_excel(file_path, sheet_name="Customers")
tickets_df = pd.read_excel(file_path, sheet_name="Support_Tickets")
transactions_df = pd.read_excel(file_path, sheet_name="Transactions")
engagement_df = pd.read_excel(file_path, sheet_name="Engagement")


# Convert ticket date (good practice)
tickets_df["ticket_date"] = pd.to_datetime(tickets_df["ticket_date"])
customers_df["join_date"] = pd.to_datetime(customers_df["join_date"])
customers_df["churn_date"] = pd.to_datetime(customers_df["churn_date"])

# Create churn flag
customers_df["churn_flag"] = customers_df["churn_date"].notnull().astype(int)

# ---------------------------------------------------
# 1️⃣ Create Quarterly Cohort
# ---------------------------------------------------

customers_df["join_quarter"] = customers_df["join_date"].dt.to_period("Q")

# ---------------------------------------------------
# 2️⃣ Calculate Cohort Churn Metrics
# ---------------------------------------------------

cohort_analysis = customers_df.groupby("join_quarter").agg(
    total_customers=("customer_id", "count"),
    churned_customers=("churn_flag", "sum")
).reset_index()

# Calculate churn rate
cohort_analysis["churn_rate"] = (
    cohort_analysis["churned_customers"] /
    cohort_analysis["total_customers"]
).round(3)

# Convert period to string for plotting
cohort_analysis["join_quarter"] = cohort_analysis["join_quarter"].astype(str)

print("\nCohort Summary:")
print(cohort_analysis)

# ---------------------------------------------------
# 3️⃣ Visualization
# ---------------------------------------------------

sns.set(style="whitegrid")

plt.figure(figsize=(10,5))
sns.lineplot(
    data=cohort_analysis,
    x="join_quarter",
    y="churn_rate",
    marker="o"
)

plt.title("Churn Rate by Join Quarter Cohort")
plt.xlabel("Join Quarter")
plt.ylabel("Churn Rate")
plt.xticks(rotation=45)
plt.ylim(0,1)
plt.tight_layout()
plt.show()

# ---------------------------------------------------
# 4️⃣ Insight Print
# ---------------------------------------------------

latest_cohort = cohort_analysis.iloc[-1]
earliest_cohort = cohort_analysis.iloc[0]

print("\n---- Cohort Insight ----")
print(f"Earliest Cohort Churn Rate: {earliest_cohort['churn_rate']:.2%}")
print(f"Latest Cohort Churn Rate: {latest_cohort['churn_rate']:.2%}")

if latest_cohort["churn_rate"] > earliest_cohort["churn_rate"]:
    print("⚠️ Recent cohorts are churning faster than older cohorts.")
else:
    print("✅ Recent cohorts are retaining better or similar to older cohorts.")
# Merge churn flag into tickets data
tickets_merged = tickets_df.merge(
    customers_df[["customer_id", "churn_flag"]],
    on="customer_id",
    how="left"
)
print("\n---- RESOLUTION TIME vs CHURN ----")

# Average resolution time per customer
avg_resolution_per_customer = tickets_merged.groupby("customer_id")[
    "resolution_time_hrs"
].mean().reset_index()

# Merge churn flag
avg_resolution_per_customer = avg_resolution_per_customer.merge(
    customers_df[["customer_id", "churn_flag"]],
    on="customer_id",
    how="left"
)

# Compare averages
resolution_analysis = avg_resolution_per_customer.groupby("churn_flag")[
    "resolution_time_hrs"
].mean().reset_index()

print("\nAverage Resolution Time by Churn Status:")
print(resolution_analysis)
plt.figure(figsize=(6,5))
sns.barplot(
    data=resolution_analysis,
    x="churn_flag",
    y="resolution_time_hrs"
)

plt.xticks([0,1], ["Active (0)", "Churned (1)"])
plt.title("Average Resolution Time vs Churn")
plt.xlabel("Churn Status")
plt.ylabel("Avg Resolution Time (Hours)")
plt.tight_layout()
plt.show()
correlation = avg_resolution_per_customer[
    ["resolution_time_hrs", "churn_flag"]
].corr().iloc[0,1]

print(f"\nCorrelation between Resolution Time and Churn: {correlation:.3f}")

print("\n---- CHURN RISK BY TICKET TOPIC ----")

# Customer-level topic impact (avoid ticket duplication bias)

# Get unique customer-topic combinations
customer_topic = tickets_merged[["customer_id", "topic", "churn_flag"]].drop_duplicates()

# Calculate churn rate by topic
topic_churn_analysis = customer_topic.groupby("topic").agg(
    total_customers=("customer_id", "count"),
    churned_customers=("churn_flag", "sum")
).reset_index()

# Churn rate
topic_churn_analysis["churn_rate"] = (
    topic_churn_analysis["churned_customers"] /
    topic_churn_analysis["total_customers"]
).round(3)

# Sort by highest churn risk
topic_churn_analysis = topic_churn_analysis.sort_values(
    by="churn_rate",
    ascending=False
)

print(topic_churn_analysis)
plt.figure(figsize=(8,5))
sns.barplot(
    data=topic_churn_analysis,
    x="topic",
    y="churn_rate"
)

plt.title("Churn Rate by Support Ticket Topic")
plt.xlabel("Ticket Topic")
plt.ylabel("Churn Rate")
plt.xticks(rotation=45)
plt.ylim(0,1)
plt.tight_layout()
plt.show()
transactions_df = pd.read_excel(file_path, sheet_name="Transactions")
transactions_df["date"] = pd.to_datetime(transactions_df["date"])
print("\n---- HIGH VALUE CHURN ANALYSIS ----")

# Revenue per customer
revenue_freq = transactions_df.groupby("customer_id").agg(
    total_revenue=("revenue", "sum"),
    purchase_count=("transaction_id", "count")

).reset_index()

# Merge into customers table
customers_enriched = customers_df.merge(
    revenue_freq,
    on="customer_id",
    how="left"
)

# Fill NA (customers with no purchases)
customers_enriched["total_revenue"] = customers_enriched["total_revenue"].fillna(0)
customers_enriched["purchase_count"] = customers_enriched["purchase_count"].fillna(0)
# Define threshold (top 25% revenue customers)
revenue_threshold = customers_enriched["total_revenue"].quantile(0.75)

customers_enriched["high_value_flag"] = (
    customers_enriched["total_revenue"] >= revenue_threshold
).astype(int)

print(f"High Value Revenue Threshold: {revenue_threshold:.2f}")
high_value_churners = customers_enriched[
    (customers_enriched["high_value_flag"] == 1) &
    (customers_enriched["churn_flag"] == 1)
]

print("\nNumber of High-Value Customers Who Churned:",
      len(high_value_churners))
revenue_lost = high_value_churners["total_revenue"].sum()
total_revenue_all = customers_enriched["total_revenue"].sum()

print(f"Revenue Lost from High-Value Churners: {revenue_lost:.2f}")
print(f"% of Total Revenue Lost: {(revenue_lost/total_revenue_all)*100:.2f}%")
print("\n--- Characteristics of High-Value Churners ---")

# Subscription plan distribution
print("\nSubscription Plan Distribution:")
print(high_value_churners["subscription_plan"].value_counts())

# Age group distribution
print("\nAge Group Distribution:")
print(high_value_churners["age_group"].value_counts())

# Average purchase frequency
print("\nAverage Purchase Count:")
print(high_value_churners["purchase_count"].mean())

# Average revenue
print("\nAverage Revenue:")
print(high_value_churners["total_revenue"].mean())

print("\n---- CHURN RISK SCORE CALCULATION ----")
# Merge churn flag into tickets
tickets_merged = tickets_df.merge(
    customers_df[["customer_id"]],
    on="customer_id",
    how="left"
)

# Negative ticket ratio per customer
ticket_stats = tickets_df.groupby("customer_id").agg(
    total_tickets=("ticket_date", "count"),
    negative_tickets=("sentiment", lambda x: (x == "Negative").sum()),
    avg_resolution_time=("resolution_time_hrs", "mean")
).reset_index()

ticket_stats["negative_ratio"] = (
    ticket_stats["negative_tickets"] /
    ticket_stats["total_tickets"]
)

ticket_stats.fillna(0, inplace=True)

purchase_stats = transactions_df.groupby("customer_id").agg(
    purchase_count=("transaction_id", "count")
).reset_index()
# Merge all metrics
risk_df = customers_df.merge(ticket_stats, on="customer_id", how="left")
risk_df = risk_df.merge(purchase_stats, on="customer_id", how="left")
risk_df = risk_df.merge(
    engagement_df[["customer_id", "login_frequency_pm", "survey_satisfaction_score"]],
    on="customer_id",
    how="left"
)

# Fill only numeric columns
numeric_cols = risk_df.select_dtypes(include=["number"]).columns
risk_df[numeric_cols] = risk_df[numeric_cols].fillna(0)

# Normalize resolution time
risk_df["resolution_norm"] = risk_df["avg_resolution_time"] / risk_df["avg_resolution_time"].max()

# Normalize login frequency (inverse because low login = high risk)
risk_df["login_norm"] = 1 - (
    risk_df["login_frequency_pm"] /
    risk_df["login_frequency_pm"].max()
)


# Normalize satisfaction (inverse)
risk_df["satisfaction_norm"] = 1 - (risk_df["survey_satisfaction_score"] /
                                     risk_df["survey_satisfaction_score"].max())

# Normalize purchase frequency (inverse)
risk_df["purchase_norm"] = 1 - (risk_df["purchase_count"] /
                                 risk_df["purchase_count"].max())
risk_df["churn_risk_score"] = (
    0.30 * risk_df["negative_ratio"] +
    0.20 * risk_df["resolution_norm"] +
    0.20 * risk_df["login_norm"] +
    0.15 * risk_df["satisfaction_norm"] +
    0.15 * risk_df["purchase_norm"]
).round(3)
active_customers_risk = risk_df[risk_df["churn_flag"] == 0]

print(active_customers_risk[[
    "customer_id",
    "churn_risk_score"
]].sort_values(by="churn_risk_score", ascending=False).head(10))

from scipy.stats import pearsonr

print("\n---- STATISTICAL CHURN DRIVER ANALYSIS ----")

# Variables to test
features = [
    "negative_ratio",
    "avg_resolution_time",
    "login_frequency_pm",
    "survey_satisfaction_score",
    "purchase_count",
    "total_tickets",
    "initial_discount"
]

# Keep only required columns
model_df = risk_df[features + ["churn_flag"]].copy()

# Drop missing values
model_df = model_df.dropna()

results = []

for feature in features:
    corr, p_value = pearsonr(model_df[feature], model_df["churn_flag"])
    
    results.append({
        "Factor": feature,
        "Correlation_with_Churn": round(corr, 4),
        "P_value": round(p_value, 6),
        "Absolute_Correlation": abs(corr)
    })

results_df = pd.DataFrame(results)

# Rank by strongest correlation
results_df = results_df.sort_values(
    by="Absolute_Correlation",
    ascending=False
).reset_index(drop=True)

results_df["Rank"] = results_df.index + 1

print("\nRanked Churn Drivers (Statistically Validated):")
print(results_df)

print("\nTop 5 Statistically Strongest Drivers:")
print(results_df.head(5))
