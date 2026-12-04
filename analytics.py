
import pandas as pd
from datetime import date


def calculate_expiry_risk(inventory, sales, lookback_days=14):

    if inventory.empty:
        return pd.DataFrame()

    inventory = inventory.copy()

    today = date.today()

    inventory["expiry_date"] = pd.to_datetime(
        inventory["expiry_date"]
    )

    inventory["days_remaining"] = (
        inventory["expiry_date"].dt.date - today
    ).apply(lambda x: x.days)

    # Calculate average daily sales for each product
    if sales.empty:
        daily_sales = {}
    else:
        sales = sales.copy()
        sales["sale_date"] = pd.to_datetime(sales["sale_date"])

        recent_sales = sales[
            sales["sale_date"] >=
            pd.Timestamp(today) - pd.Timedelta(days=lookback_days)
        ]

        daily_sales = (
            recent_sales.groupby("product_name")["quantity"]
            .sum() / lookback_days
        ).to_dict()

    inventory["avg_daily_sales"] = (
        inventory["product_name"]
        .map(daily_sales)
        .fillna(0)
    )

    # Estimate how many units can be sold before expiry
    inventory["expected_demand"] = (
        inventory["avg_daily_sales"] *
        inventory["days_remaining"].clip(lower=0)
    )

    # Estimate stock that may remain unsold
    inventory["projected_unsold"] = (
        inventory["quantity"] -
        inventory["expected_demand"]
    ).clip(lower=0)

    inventory["projected_unsold"] = (
        inventory["projected_unsold"].round().astype(int)
    )

    # Estimate financial loss using cost price
    inventory["estimated_loss"] = (
        inventory["projected_unsold"] *
        inventory["cost_price"]
    )

    # Assign risk levels
    def assign_risk(row):

        if row["days_remaining"] < 0:
            return "Expired"

        elif row["days_remaining"] <= 3 and row["quantity"] > 0:
            return "Critical"

        elif row["days_remaining"] <= 7 and row["quantity"] > 0:
            return "High"

        elif row["projected_unsold"] > 0:
            return "Medium"

        else:
            return "Low"

    inventory["risk_level"] = inventory.apply(
        assign_risk, axis=1
    )

    return inventory


def calculate_summary(analysis):

    if analysis.empty:
        return {
            "total_stock": 0,
            "at_risk": 0,
            "expired": 0,
            "estimated_loss": 0
        }

    total_stock = int(analysis["quantity"].sum())

    at_risk = int(
        analysis["risk_level"].isin(
            ["Critical", "High", "Medium"]
        ).sum()
    )

    expired = int(
        analysis.loc[
            analysis["risk_level"] == "Expired",
            "quantity"
        ].sum()
    )

    estimated_loss = float(
        analysis["estimated_loss"].sum()
    )

    return {
        "total_stock": total_stock,
        "at_risk": at_risk,
        "expired": expired,
        "estimated_loss": estimated_loss
    }


def calculate_sales_summary(sales):

    if sales.empty:
        return pd.DataFrame(
            columns=["product_name", "quantity", "revenue"]
        )

    summary = (
        sales.groupby("product_name")
        .agg(
            quantity=("quantity", "sum"),
            revenue=("revenue", "sum")
        )
        .reset_index()
    )

    return summary
