"""Compare fresh local model answers with independent SQLite queries."""
import sqlite3
import sys
from contextlib import closing

from chat import Chat
from database import DB

# Each pair contains only the question sent to Chat and a separate reference query.
CASES = [
    ('How many orders came from Madurai?', "SELECT count(*) FROM orders WHERE customer_id IN (SELECT customer_id FROM customers WHERE city='Madurai')"),
    ('And for Erode?', "SELECT count(*) FROM orders WHERE customer_id IN (SELECT customer_id FROM customers WHERE city='Erode')"),
    ('How many customers live in Trichy?', "SELECT count(*) FROM customers WHERE city='Trichy'"),
    ('What about Chennai?', "SELECT count(*) FROM customers WHERE city='Chennai'"),
    ('How many orders did Priya place?', "SELECT count(*) FROM orders WHERE customer_id IN (SELECT customer_id FROM customers WHERE name='Priya')"),
    ('Which city does Ravi live in?', "SELECT city FROM customers WHERE name='Ravi'"),
    ('What is the list price of the Router?', "SELECT price FROM products WHERE name='Router'"),
    ('What is the average list price of all products?', 'SELECT avg(price) FROM products'),
    ('How many products cost more than 5000?', 'SELECT count(*) FROM products WHERE price>5000'),
    ('List the two cheapest products with their prices.', 'SELECT name,price FROM products ORDER BY price,name LIMIT 2'),
    ('How many orders were placed in March 2026?', "SELECT count(*) FROM orders WHERE substr(order_date,1,7)='2026-03'"),
    ('What is the earliest order date?', 'SELECT min(order_date) FROM orders'),
    ('How many orders were cancelled?', "SELECT count(*) FROM orders WHERE status='cancelled'"),
    ('How many delivered orders came from Salem?', "SELECT count(*) FROM orders WHERE status='delivered' AND customer_id IN (SELECT customer_id FROM customers WHERE city='Salem')"),
    ('What is the total value of all shipped orders?', "SELECT sum(quantity*unit_price) FROM order_items WHERE order_id IN (SELECT order_id FROM orders WHERE status='shipped')"),
    ('How many units of Mouse were sold across all order statuses?', "SELECT sum(quantity) FROM order_items WHERE product_id IN (SELECT product_id FROM products WHERE name='Mouse')"),
    ('How many different cities do customers live in?', 'SELECT count(distinct city) FROM customers'),
    ('How many products are in the Audio category?', "SELECT count(*) FROM products WHERE category='Audio'"),
    ('How many orders came from Mumbai?', "SELECT count(*) FROM orders JOIN customers USING(customer_id) WHERE city='Mumbai'"),
    ('List customer names in Erode alphabetically.', "SELECT name FROM customers WHERE city='Erode' ORDER BY name")
]


def local_only(event, args):
    if event in ('socket.connect', 'socket.getaddrinfo'):
        host = args[1][0] if event == 'socket.connect' else args[0]
        if host != '127.0.0.1':
            raise RuntimeError('External network disabled for this test')


if __name__ == '__main__':
    sys.addaudithook(local_only)
    failures = []
    with closing(sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True)) as db:
        for index, (question, reference) in enumerate(CASES, 1):
            if index not in (2, 4):
                chat = Chat()
            result = chat.ask(question)
            expected = db.execute(reference).fetchall()
            print(index, result['answer'], result.get('sql'), flush=True)
            if result.get('rows') != expected:
                failures.append(index)
                print('Expected', expected, flush=True)
    if failures:
        raise SystemExit(f'Failed checks {failures}')
    print('All 20 checks passed.')
