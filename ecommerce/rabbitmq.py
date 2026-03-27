import pika

EXCHANGE_NAME = "orders"


def get_connection(host: str, port: int, username: str, password: str):
    credentials = pika.PlainCredentials(username, password)
    return pika.BlockingConnection(
        pika.ConnectionParameters(host=host, port=port, credentials=credentials)
    )
