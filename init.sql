CREATE TABLE IF NOT EXISTS orders.purchases (
    order_id     String,
    user_id      String,
    product      String,
    category     String,
    amount       Float64,
    quantity     UInt32,
    country      String,
    created_at   DateTime
) ENGINE = MergeTree()
ORDER BY created_at;
