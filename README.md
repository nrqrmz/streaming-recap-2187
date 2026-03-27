# Black Friday Streaming Recap

Simulate Black Friday e-commerce traffic to experience the real benefits of streaming architecture: **RabbitMQ** for message queuing, **ClickHouse** for real-time analytics, and **Grafana** for live dashboards.

## Architecture

```
Producer (burst traffic patterns)
    │
    ▼
RabbitMQ Fanout Exchange ("orders")
    │
    ├──▶ clickhouse_orders queue ──▶ consumer_clickhouse.py ──▶ ClickHouse
    │                                                             │
    └──▶ display_orders queue ──▶ consumer_display.py             │
              (Rich terminal)                                     ▼
                                                            Grafana Dashboard
                                                          (localhost:3000)
```

The producer generates orders with realistic burst patterns (baseline → flash sale → mega spike). A RabbitMQ fanout exchange broadcasts each order to two independent consumers: one indexes into ClickHouse for analytics, the other displays a live terminal feed.

## Setup

```bash
# Install Python dependencies
poetry install

# Start all services (RabbitMQ, ClickHouse, Grafana)
docker compose up -d

# Wait ~30s for services to initialize
```

**Service UIs:**
- Grafana: http://localhost:3000 (admin / admin)
- RabbitMQ Management: http://localhost:15672 (rmq / 123456)

## Run the Pipeline

Open **3 terminals** in this directory:

```bash
# Terminal 1: ClickHouse consumer (indexes orders into the database)
make consumer-clickhouse

# Terminal 2: Display consumer (live Rich table in terminal)
make consumer-display

# Terminal 3: Start the Black Friday producer!
make producer
```

Now open Grafana and watch the **Black Friday - Real-Time Streaming** dashboard update every 5 seconds.

## Traffic Patterns

The producer cycles every 2 minutes through:

| Phase      | Duration | Rate         | What's happening            |
|------------|----------|--------------|-----------------------------|
| Baseline   | 80s      | ~10 orders/s | Normal traffic              |
| Flash Sale | 20s      | ~50 orders/s | Flash deal announced        |
| Mega Spike | 20s      | ~100 orders/s| Door-buster deal goes live  |

## Experiments: See Streaming Benefits

### 1. Fault Tolerance
1. Stop the ClickHouse consumer (Ctrl+C in Terminal 1)
2. Keep the producer running — orders queue up in RabbitMQ
3. Check RabbitMQ UI: see the `clickhouse_orders` queue growing
4. The display consumer keeps running fine (decoupled!)
5. Restart the ClickHouse consumer — it catches up, Grafana backfills the gap

### 2. Multiple Producers
Run a second producer in another terminal — watch throughput double in Grafana.

### 3. Analytics on Live Data
While the pipeline runs, query ClickHouse directly:

```bash
make queries
```

This runs analytical queries (revenue/minute, top categories, orders/second) on the live data.

### 4. ClickHouse Speed
After accumulating thousands of orders, notice how ClickHouse returns analytical results instantly — that's the power of a columnar OLAP database.

## Cleanup

```bash
docker compose down -v
```
