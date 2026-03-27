import os

from clickhouse_driver import Client
from rich.console import Console
from rich.table import Table


def query_clickhouse(query: str):
    with Client(
        host="localhost",
        port=9000,
        user="rmq",
        password=os.environ.get("CLICKHOUSE_PASSWORD", "123456"),
        database="orders",
    ) as client:
        return client.execute(query)


def revenue_per_minute():
    return query_clickhouse(
        "SELECT toStartOfMinute(created_at) as minute, "
        "sum(amount * quantity) as total_revenue, "
        "count() as order_count "
        "FROM purchases "
        "GROUP BY minute "
        "ORDER BY minute"
    )


def top_categories():
    return query_clickhouse(
        "SELECT category, "
        "sum(amount * quantity) as total_revenue, "
        "count() as order_count "
        "FROM purchases "
        "GROUP BY category "
        "ORDER BY total_revenue DESC "
        "LIMIT 5"
    )


def orders_per_second():
    return query_clickhouse(
        "SELECT toStartOfSecond(created_at) as second, "
        "count() as order_count "
        "FROM purchases "
        "WHERE created_at > now() - INTERVAL 5 MINUTE "
        "GROUP BY second "
        "ORDER BY second"
    )


def total_stats():
    return query_clickhouse(
        "SELECT count() as total_orders, "
        "sum(amount * quantity) as total_revenue, "
        "avg(amount * quantity) as avg_order_value "
        "FROM purchases"
    )


if __name__ == "__main__":
    console = Console()

    console.print("\n[bold cyan]== Total Stats ==[/bold cyan]")
    stats = total_stats()
    if stats and stats[0]:
        orders, revenue, avg = stats[0]
        console.print(f"  Total orders:      {orders:,}")
        console.print(f"  Total revenue:     ${revenue:,.2f}")
        console.print(f"  Avg order value:   ${avg:,.2f}")

    console.print("\n[bold cyan]== Top Categories by Revenue ==[/bold cyan]")
    table = Table()
    table.add_column("Category", style="green")
    table.add_column("Revenue", justify="right", style="yellow")
    table.add_column("Orders", justify="right")
    for cat, rev, count in top_categories():
        table.add_row(cat, f"${rev:,.2f}", str(count))
    console.print(table)

    console.print("\n[bold cyan]== Revenue Per Minute (last 10) ==[/bold cyan]")
    table = Table()
    table.add_column("Minute", style="magenta")
    table.add_column("Revenue", justify="right", style="yellow")
    table.add_column("Orders", justify="right")
    for minute, rev, count in revenue_per_minute()[-10:]:
        table.add_row(str(minute), f"${rev:,.2f}", str(count))
    console.print(table)

    console.print("\n[bold cyan]== Orders/Second (last 30s) ==[/bold cyan]")
    table = Table()
    table.add_column("Second", style="magenta")
    table.add_column("Orders", justify="right", style="green")
    for second, count in orders_per_second()[-30:]:
        table.add_row(str(second), str(count))
    console.print(table)
