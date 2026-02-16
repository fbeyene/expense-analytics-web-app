import os
from datetime import datetime
import pandas as pd
import plotly.express as px
import plotly.io as pio
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

UPLOAD_FOLDER = "data"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        file = request.files.get("file")
        if not file or file.filename == "":
            return render_template("index.html", error="Please upload a CSV file")

        filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
        file.save(filepath)
        return redirect(url_for("dashboard", filename=file.filename))

    return render_template("index.html")


@app.route("/dashboard/<filename>")
def dashboard(filename):
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    df = pd.read_csv(filepath)

    required = {"date", "category", "amount"}
    if not required.issubset(df.columns):
        return "CSV must contain: date, category, amount columns."

    # Clean data
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df = df.dropna(subset=["date", "amount"])

    # Category filter
    selected_category = request.args.get("category", "All")
    categories = sorted(df["category"].unique())

    if selected_category != "All":
        df = df[df["category"] == selected_category]

    # KPIs
    total_expense = round(df["amount"].sum(), 2)
    avg_expense = round(df["amount"].mean(), 2)
    record_count = int(len(df))
    max_expense = round(df["amount"].max(), 2)
    min_expense = round(df["amount"].min(), 2)

    category_totals = df.groupby("category")["amount"].sum()
    top_category = category_totals.idxmax()
    top_category_amount = round(category_totals.max(), 2)

    # Bar chart
    bar_fig = px.bar(
        category_totals.reset_index(),
        x="category",
        y="amount",
        title="Expense by Category"
    )

    bar_fig.update_layout(
        title_font=dict(size=18, family="Arial", color="black"),

        xaxis_title="Category",
        yaxis_title="Amount",

        # ✅ Label angle fix
        xaxis=dict(
            tickangle=-50
        ),

        # ✅ Darker chart background
        plot_bgcolor="#eef2f7",
        paper_bgcolor="rgba(0,0,0,0)"
    )

    # Pie chart (exploded)
    pie_fig = px.pie(
        category_totals.reset_index(),
        names="category",
        values="amount",
        title="Expense Distribution"
    )

    pie_fig.update_traces(pull=[0.2] * len(category_totals))

    pie_fig.update_layout(
        plot_bgcolor="#eef2f7",
        paper_bgcolor="rgba(0,0,0,0)",

    )

    # Monthly aggregation (REQUIRED for line chart)
    monthly = (
        df.resample("ME", on="date")["amount"]
        .sum()
        .reset_index()
    )

    # Monthly trend
    line_fig = px.line(
        monthly,
        x="date",
        y="amount",
        title="Monthly Expense Trend",
        markers=True
    )

    line_fig.update_layout(
        title_font=dict(size=18, family="Arial", color="black"),
        yaxis_title="Amount",
        xaxis_title="Date",

        # ✅ Darker chart background
        plot_bgcolor="#eef2f7",
        paper_bgcolor="rgba(0,0,0,0)"
    )

    # AI Insights (rule-based)
    insights = []
    if total_expense > 5000:
        insights.append("Overall spending is high. Review major cost drivers.")
    if avg_expense > 150:
        insights.append("Average transaction value is relatively high.")
    if top_category_amount / total_expense > 0.4:
        insights.append(f"{top_category} dominates spending and may need cost control.")
    if record_count < 50:
        insights.append("Low transaction volume may limit trend accuracy.")
    if not insights:
        insights.append("Spending patterns appear stable with no major anomalies.")

    return render_template(
        "dashboard.html",
        filename=filename,
        categories=categories,
        selected_category=selected_category,
        total_expense=total_expense,
        avg_expense=avg_expense,
        record_count=record_count,
        max_expense=max_expense,
        min_expense=min_expense,
        top_category=top_category,
        top_category_amount=top_category_amount,
        insights=insights,
        bar_chart=pio.to_html(bar_fig, full_html=False),
        pie_chart=pio.to_html(pie_fig, full_html=False),
        line_chart=pio.to_html(line_fig, full_html=False),
        year=datetime.now().year
    )


if __name__ == "__main__":
    app.run(debug=True)