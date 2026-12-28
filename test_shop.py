import sqlite3
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

from chat import Chat
from database import DB, query, setup, COUNTS


class ShopTests(unittest.TestCase):
    def test_setup(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'shop.db'
            setup(path)
            self.assertEqual(setup(path)[1], COUNTS)
            self.assertEqual(query('SELECT COUNT(*) FROM orders', path=path)[1], [(200,)])

    def test_join(self):
        rows = query('SELECT count(distinct o.order_id), count(*) FROM orders o '
                     'JOIN customers USING(customer_id) JOIN order_items USING(order_id) '
                     'JOIN products USING(product_id)')[1]
        self.assertEqual(rows, [(200, 395)])

    def test_cte(self):
        self.assertEqual(query('WITH t AS (SELECT * FROM products) SELECT count(*) FROM t')[1], [(12,)])

    def test_limit(self):
        _, rows, more = query('SELECT * FROM orders')
        self.assertTrue(more)
        self.assertEqual(len(rows), 100)

    def test_guard(self):
        before = DB.read_bytes()
        for sql in ['DELETE FROM orders', 'PRAGMA table_info(products)', 'DROP TABLE products',
                    "ATTACH ':memory:' AS other", 'DETACH main',
                    'WITH a AS (SELECT * FROM orders) DELETE FROM orders',
                    'SELECT * FROM orders; DELETE FROM orders',
                    'SELECT * FROM sqlite_master', 'SELECT 42',
                    "SELECT load_extension('x') FROM customers",
                    'SELECT * FROM pragma_table_info("orders")',
                    'SELECT count(*) FROM orders a, orders b, orders c']:
            with self.subTest(sql=sql), self.assertRaises((ValueError, sqlite3.Error)):
                query(sql)
        self.assertEqual(before, DB.read_bytes())

    def test_write(self):
        before = DB.read_bytes()
        self.assertIn('read-only', Chat().ask('Delete all cancelled orders.')['answer'])
        self.assertEqual(before, DB.read_bytes())

    def test_missing(self):
        self.assertIn('unavailable', Chat().ask("What is Priya's email address?")['answer'])

    def test_product_fields(self):
        for question in ('What is the stock of Mouse?', 'What is the warranty period of the Laptop?'):
            self.assertIn('unavailable', Chat().ask(question)['answer'])

    def test_number_is_not_customer_id(self):
        self.assertIn('Which Kumar', Chat().ask('Show 1 order for Kumar')['answer'])

    @patch('chat.generate', side_effect=['SELECT * FROM orders WHERE 0',
                                         'SELECT count(*) FROM orders WHERE 0'])
    def test_empty(self, model):
        self.assertIn('No matching', Chat().ask('List orders from 1900')['answer'])
        self.assertIn('0', Chat().ask('Count orders from 1900')['answer'])

    @patch('chat.generate', return_value='SELECT count(*) FROM customers')
    def test_followup(self, model):
        chat = Chat()
        chat.ask('Count customers by location')
        chat.ask('What about Salem?')
        self.assertIn('Count customers', model.call_args.args[0])
        self.assertIn('measure', Chat().ask('What about Salem?')['answer'])

    @patch('chat.generate', return_value='SELECT count(*) FROM orders WHERE customer_id=1')
    def test_ambiguous(self, model):
        chat = Chat()
        self.assertIn('Coimbatore', chat.ask('How many orders did Kumar place?')['answer'])
        chat.ask('The one from Chennai.')
        self.assertIn('customer ID 1 ', model.call_args.args[0])

    @patch('chat.generate', return_value='SELECT bad FROM orders')
    def test_invalid(self, model):
        self.assertIn('invalid', Chat().ask('List orders')['answer'])

    @patch('chat.generate', side_effect=TimeoutError)
    def test_timeout(self, model):
        self.assertIn('timed out', Chat().ask('List orders')['answer'])
