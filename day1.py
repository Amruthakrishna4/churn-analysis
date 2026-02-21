import pandas as pd

# File path (adjust if needed)
file_path = r"C:\Users\homav\churn_project\gourmet_gear_box_dataset.xlsx"

# Load each sheet
customers_df = pd.read_excel(file_path, sheet_name="Customers")
transactions_df = pd.read_excel(file_path, sheet_name="Transactions")
tickets_df = pd.read_excel(file_path, sheet_name="Support_Tickets")
engagement_df = pd.read_excel(file_path, sheet_name="Engagement")

print("Data loaded successfully!\n")

print(customers_df.head())

print("Customers:")
print(customers_df.head())
print("\nTransactions:")
print(transactions_df.head())

print("\nSupport Tickets:")
print(tickets_df.head())

print("\nEngagement:")
print(engagement_df.head())
# Convert date columns
customers_df["join_date"] = pd.to_datetime(customers_df["join_date"])
customers_df["churn_date"] = pd.to_datetime(customers_df["churn_date"])

transactions_df["date"] = pd.to_datetime(transactions_df["date"])
tickets_df["ticket_date"] = pd.to_datetime(tickets_df["ticket_date"])
engagement_df["last_active_date"] = pd.to_datetime(engagement_df["last_active_date"])
print("\nData types after conversion:")
print(customers_df.dtypes)
print("\n--- Dataset Shapes ---")
print("Customers:", customers_df.shape)
print("Transactions:", transactions_df.shape)
print("Tickets:", tickets_df.shape)
print("Engagement:", engagement_df.shape)

print("---- DUPLICATE CHECK ----")

print("Customers duplicates:", customers_df.duplicated().sum())
print("Transactions duplicates:", transactions_df.duplicated().sum())
print("Tickets duplicates:", tickets_df.duplicated().sum())
print("Engagement duplicates:", engagement_df.duplicated().sum())

print("\n---- PRIMARY KEY DUPLICATES ----")

print("Duplicate customer_id in Customers:",
      customers_df["customer_id"].duplicated().sum())

print("Duplicate transaction_id:",
      transactions_df["transaction_id"].duplicated().sum())

print("Duplicate ticket_id:",
      tickets_df["ticket_id"].duplicated().sum())

print("Duplicate customer_id in Engagement (should be 0):",
      engagement_df["customer_id"].duplicated().sum())

print("\n---- FOREIGN KEY VALIDATION ----")

invalid_transactions = transactions_df[
    ~transactions_df["customer_id"].isin(customers_df["customer_id"])
]

invalid_tickets = tickets_df[
    ~tickets_df["customer_id"].isin(customers_df["customer_id"])
]

invalid_engagement = engagement_df[
    ~engagement_df["customer_id"].isin(customers_df["customer_id"])
]

print("Invalid transaction customer IDs:", len(invalid_transactions))
print("Invalid ticket customer IDs:", len(invalid_tickets))
print("Invalid engagement customer IDs:", len(invalid_engagement))
print("\n---- CITY CONSISTENCY CHECK ----")
print("Unique cities:")
print(customers_df["city"].unique())

print("\n---- SATISFACTION SCORE CHECK ----")

invalid_scores = engagement_df[
    (engagement_df["survey_satisfaction_score"] < 1) |
    (engagement_df["survey_satisfaction_score"] > 10)
]

print("Invalid satisfaction scores:", len(invalid_scores))
print("---Customer Lifetime--")

# Ensure datetime format (safe practice)
customers_df["join_date"] = pd.to_datetime(customers_df["join_date"])
customers_df["churn_date"] = pd.to_datetime(customers_df["churn_date"])

# If churn_date is NULL (active customer), use today's date
customers_df["effective_end_date"] = customers_df["churn_date"].fillna(pd.Timestamp.today())

# Calculate lifetime in days
customers_df["customer_lifetime_days"] = (
    customers_df["effective_end_date"] - customers_df["join_date"]
).dt.days

# Optional: Convert to months (more business-friendly)
customers_df["customer_lifetime_months"] = (
    customers_df["customer_lifetime_days"] / 30
).round(1)

print(customers_df[[
    "customer_id",
    "join_date",
    "churn_date",
    "customer_lifetime_days",
    "customer_lifetime_months"
]].head())

print('---churn flag---')
# Create Churn Flag
customers_df["churn_flag"] = customers_df["churn_date"].notnull().astype(int)

# Preview
print(customers_df[["customer_id", "churn_date", "churn_flag"]].head())
print('---revenue---')
# Total revenue per customer
revenue_per_customer = transactions_df.groupby("customer_id")["revenue"].sum().reset_index()

revenue_per_customer.rename(columns={"revenue": "total_revenue"}, inplace=True)
# Merge revenue into customers table
customers_df = customers_df.merge(revenue_per_customer, on="customer_id", how="left")

# Avoid division by zero
customers_df["customer_lifetime_months"] = customers_df["customer_lifetime_months"].replace(0, 0.1)

# Calculate average monthly revenue
customers_df["avg_monthly_revenue"] = (
    customers_df["total_revenue"] / customers_df["customer_lifetime_months"]
).round(2)
tickets_per_customer = tickets_df.groupby("customer_id").size().reset_index(name="total_tickets")

# Merge into customers table
customers_df = customers_df.merge(tickets_per_customer, on="customer_id", how="left")

# Customers with no tickets → fill with 0
customers_df["total_tickets"] = customers_df["total_tickets"].fillna(0).astype(int)
print(customers_df[[
    "customer_id",
    "churn_flag",
    "total_revenue",
    "avg_monthly_revenue",
    "total_tickets"
]].head())

# Overall Churn Rate

print("---overall churn---")
overall_churn_rate = customers_df["churn_flag"].mean()

print(f"Overall Churn Rate: {overall_churn_rate:.2%}")

print("---univariate---")
import matplotlib.pyplot as plt
import seaborn as sns

sns.set(style="whitegrid")
plt.figure(figsize=(8,5))
sns.countplot(data=customers_df, x="age_group", order=customers_df["age_group"].value_counts().index)

plt.title("Distribution of Age Groups")
plt.xlabel("Age Group")
plt.ylabel("Count")
plt.xticks(rotation=45)
plt.show()

print("Subscription Plan Distribution")
plt.figure(figsize=(8,5))
sns.countplot(data=customers_df, x="subscription_plan", order=customers_df["subscription_plan"].value_counts().index)

plt.title("Distribution of Subscription Plans")
plt.xlabel("Subscription Plan")
plt.ylabel("Count")
plt.show()
print("Satisfaction Score Distribution")
plt.figure(figsize=(8,5))
sns.histplot(engagement_df["survey_satisfaction_score"], bins=10, kde=True)

plt.title("Distribution of Satisfaction Scores")
plt.xlabel("Satisfaction Score")
plt.ylabel("Frequency")
plt.show()

churn_by_age = customers_df.groupby("age_group")["churn_flag"].mean().reset_index()

print(churn_by_age)

plt.figure(figsize=(8,5))
sns.barplot(data=churn_by_age, x="age_group", y="churn_flag")

plt.title("Churn Rate by Age Group")
plt.ylabel("Churn Rate")
plt.xlabel("Age Group")
plt.xticks(rotation=45)
plt.ylim(0,1)
plt.show()

# Merge churn_flag into tickets table
tickets_merged = tickets_df.merge(
    customers_df[["customer_id", "churn_flag"]],
    on="customer_id",
    how="left"
)

# Calculate churn rate by sentiment
churn_by_sentiment = tickets_merged.groupby("sentiment")["churn_flag"].mean().reset_index()

print(churn_by_sentiment)

# Plot
plt.figure(figsize=(8,5))
sns.barplot(data=churn_by_sentiment, x="sentiment", y="churn_flag")

plt.title("Churn Rate by Ticket Sentiment")
plt.ylabel("Churn Rate")
plt.xlabel("Sentiment")
plt.ylim(0,1)
plt.show()



