import argparse
import datetime
import json
import os

from clickhouse_driver import Client

from ecommerce import rabbitmq


def clickhouse_callback(channel, method, properties, body):
    parsed = json.loads(body)
    parsed["created_at"] = datetime.datetime.fromisoformat(parsed["created_at"])

    with Client(
        host="localhost",
        port=9000,
        user="rmq",
        password=os.environ.get("CLICKHOUSE_PASSWORD", "123456"),
        database="orders",
    ) as client:
        client.execute(
            "INSERT INTO purchases (order_id, user_id, product, category, amount, quantity, country, created_at) VALUES",
            [parsed],
        )

    print(f"[✓] {parsed['order_id']} | {parsed['product']:20s} | ${parsed['amount'] * parsed['quantity']:>8.2f} | {parsed['country']}")


def receive_orders(host: str, port: int, rmq_username: str, rmq_password: str):
    connection = rabbitmq.get_connection(host, port, rmq_username, rmq_password)
    channel = connection.channel()
    channel.exchange_declare(exchange=rabbitmq.EXCHANGE_NAME, exchange_type="fanout")

    result = channel.queue_declare(queue="clickhouse_orders", exclusive=True)
    queue_name = result.method.queue
    channel.queue_bind(exchange=rabbitmq.EXCHANGE_NAME, queue=queue_name)

    print("[*] ClickHouse consumer started. Waiting for orders... Ctrl+C to stop.")
    channel.basic_consume(queue=queue_name, on_message_callback=clickhouse_callback, auto_ack=True)

    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print("\n[*] ClickHouse consumer stopped.")
        connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ClickHouse Order Consumer")
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=5672)
    parser.add_argument("--rmq-username", default="rmq")
    parser.add_argument("--rmq-password", default=os.environ.get("RABBITMQ_DEFAULT_PASS", "123456"))
    args = parser.parse_args()

    receive_orders(args.host, args.port, args.rmq_username, args.rmq_password)
