include ../../../make.inc

producer:
	poetry run python -m ecommerce.producer

consumer-clickhouse:
	poetry run python -m ecommerce.consumer_clickhouse

consumer-display:
	poetry run python -m ecommerce.consumer_display

queries:
	poetry run python -m ecommerce.clickhouse_queries
