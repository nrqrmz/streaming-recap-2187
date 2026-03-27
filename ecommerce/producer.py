import argparse
import datetime
import json
import os
import random
import time

from ecommerce import rabbitmq

CATALOG = {
    "Electronics": [
        ("Wireless Headphones", 79.99),
        ("USB-C Hub", 34.99),
        ("Mechanical Keyboard", 129.99),
        ("4K Monitor", 349.99),
        ("Smartphone Case", 19.99),
    ],
    "Clothing": [
        ("Winter Jacket", 89.99),
        ("Running Shoes", 119.99),
        ("Wool Scarf", 29.99),
        ("Denim Jeans", 59.99),
    ],
    "Home": [
        ("Coffee Maker", 49.99),
        ("Desk Lamp", 24.99),
        ("Throw Blanket", 34.99),
        ("Candle Set", 19.99),
    ],
    "Books": [
        ("Python Cookbook", 39.99),
        ("Data Engineering Guide", 44.99),
        ("Sci-Fi Novel", 14.99),
    ],
    "Toys": [
        ("Board Game", 29.99),
        ("LEGO Set", 59.99),
        ("Puzzle 1000pc", 19.99),
    ],
}

COUNTRIES = ["US", "US", "US", "UK", "UK", "DE", "FR", "JP", "BR", "IN"]

order_counter = 0


def generate_order() -> dict:
    global order_counter
    order_counter += 1

    category = random.choice(list(CATALOG.keys()))
    product, base_price = random.choice(CATALOG[category])
    price_variation = random.uniform(0.85, 1.15)

    return {
        "order_id": f"BF-{order_counter:06d}",
        "user_id": f"user_{random.randint(1, 10000)}",
        "product": product,
        "category": category,
        "amount": round(base_price * price_variation, 2),
        "quantity": random.choices([1, 2, 3, 4, 5], weights=[50, 25, 15, 7, 3])[0],
        "country": random.choice(COUNTRIES),
        "created_at": datetime.datetime.now(datetime.UTC).isoformat(),
    }


class PhaseManager:
    """Generates organic, non-cyclical traffic patterns."""

    PHASES = [
        ("BASELINE",   (0.05, 0.12)),    # ~8-20 orders/sec
        ("FLASH SALE",  (0.01, 0.025)),   # ~40-100 orders/sec
        ("MEGA SPIKE",  (0.005, 0.012)),  # ~80-200 orders/sec
        ("COOL DOWN",   (0.06, 0.15)),    # ~7-17 orders/sec
    ]

    DURATIONS = {
        "BASELINE":   (40, 120),
        "FLASH SALE":  (10, 30),
        "MEGA SPIKE":  (5, 20),
        "COOL DOWN":   (15, 40),
    }

    def __init__(self):
        self._pick_next_phase(force="BASELINE")

    def _pick_next_phase(self, force=None):
        if force:
            name = force
        else:
            weights = [4, 2, 1, 3]  # baseline most likely, mega spike least
            name = random.choices(
                [p[0] for p in self.PHASES], weights=weights
            )[0]
        delay_range = next(r for n, r in self.PHASES if n == name)
        lo, hi = self.DURATIONS[name]
        self.current_phase = name
        self.delay_range = delay_range
        self.phase_end = time.time() + random.uniform(lo, hi)

    def get_phase(self) -> tuple[str, float]:
        if time.time() >= self.phase_end:
            self._pick_next_phase()
        lo, hi = self.delay_range
        delay = random.uniform(lo, hi)
        return self.current_phase, delay


phase_manager = PhaseManager()


def publish_orders(host: str, port: int, rmq_username: str, rmq_password: str):
    connection = rabbitmq.get_connection(host, port, rmq_username, rmq_password)
    channel = connection.channel()
    channel.exchange_declare(exchange=rabbitmq.EXCHANGE_NAME, exchange_type="fanout")

    print("[*] Black Friday Producer started. Ctrl+C to stop.")
    print("[*] Random phases: baseline, flash sale, mega spike, cool down\n")

    count_window_start = time.time()
    count_in_window = 0

    try:
        while True:
            order = generate_order()
            channel.basic_publish(
                exchange=rabbitmq.EXCHANGE_NAME,
                routing_key="",
                body=json.dumps(order),
            )

            count_in_window += 1
            now = time.time()
            phase, delay = phase_manager.get_phase()

            if now - count_window_start >= 1.0:
                rate = count_in_window / (now - count_window_start)
                print(
                    f"\r  [{phase:>10}] "
                    f"Order {order['order_id']} | "
                    f"{rate:.0f} orders/sec | "
                    f"Total: {order_counter}",
                    end="",
                    flush=True,
                )
                count_in_window = 0
                count_window_start = now

            time.sleep(delay)

    except KeyboardInterrupt:
        print(f"\n\n[*] Stopped. Total orders published: {order_counter}")
        connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Black Friday Order Producer")
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=5672)
    parser.add_argument("--rmq-username", default="rmq")
    parser.add_argument("--rmq-password", default=os.environ.get("RABBITMQ_DEFAULT_PASS", "123456"))
    args = parser.parse_args()

    publish_orders(args.host, args.port, args.rmq_username, args.rmq_password)
