import argparse
import json
import os
import time

from rich.live import Live
from rich.table import Table

from ecommerce import rabbitmq

orders_received = []
total_count = 0
rate_start = time.time()
rate_count = 0


def make_table() -> Table:
    global total_count, rate_start, rate_count

    now = time.time()
    elapsed = now - rate_start
    rate = rate_count / elapsed if elapsed > 0 else 0

    table = Table(
        title=f"Black Friday Live Orders  |  Total: {total_count:,}  |  {rate:.0f} orders/sec"
    )
    table.add_column("#", justify="right", style="dim", width=6)
    table.add_column("Order ID", style="bold white")
    table.add_column("Product", style="cyan")
    table.add_column("Category", style="blue")
    table.add_column("Amount", justify="right", style="green")
    table.add_column("Qty", justify="center")
    table.add_column("Country", justify="center", style="magenta")
    table.add_column("User", style="dim")

    for i, order in enumerate(reversed(orders_received[-20:]), 1):
        amount = order["amount"] * order["quantity"]
        if amount >= 150:
            amount_style = "[bold red]"
        elif amount >= 50:
            amount_style = "[yellow]"
        else:
            amount_style = "[green]"

        table.add_row(
            str(total_count - i + 1),
            order["order_id"],
            order["product"],
            order["category"],
            f"{amount_style}${amount:.2f}",
            str(order["quantity"]),
            order["country"],
            order["user_id"],
        )

    return table


def make_live_callback(live: Live):
    def callback(channel, method, properties, body):
        global total_count, rate_count
        order = json.loads(body)
        orders_received.append(order)
        if len(orders_received) > 100:
            orders_received.pop(0)
        total_count += 1
        rate_count += 1
        live.update(make_table())

    return callback


def receive_orders(host: str, port: int, rmq_username: str, rmq_password: str):
    connection = rabbitmq.get_connection(host, port, rmq_username, rmq_password)
    channel = connection.channel()
    channel.exchange_declare(exchange=rabbitmq.EXCHANGE_NAME, exchange_type="fanout")

    result = channel.queue_declare(queue="display_orders", exclusive=True)
    queue_name = result.method.queue
    channel.queue_bind(exchange=rabbitmq.EXCHANGE_NAME, queue=queue_name)

    print("[*] Display consumer started. Waiting for orders... Ctrl+C to stop.\n")

    with Live(make_table(), refresh_per_second=4) as live:
        callback = make_live_callback(live)
        channel.basic_consume(queue=queue_name, on_message_callback=callback, auto_ack=True)
        try:
            channel.start_consuming()
        except KeyboardInterrupt:
            print("\n[*] Display consumer stopped.")
            connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Display Order Consumer")
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=5672)
    parser.add_argument("--rmq-username", default="rmq")
    parser.add_argument("--rmq-password", default=os.environ.get("RABBITMQ_DEFAULT_PASS", "123456"))
    args = parser.parse_args()

    receive_orders(args.host, args.port, args.rmq_username, args.rmq_password)
