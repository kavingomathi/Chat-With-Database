# Shop questions

Local Ollama model — qwen2.5-coder:1.5b

## 1. How many orders came from Chennai?

57 orders

| orders_count |
| --- |
| 57 |

```sql
SELECT COUNT(DISTINCT o.order_id) AS orders_count FROM orders o JOIN customers c ON o.customer_id = c.customer_id WHERE c.city = 'Chennai'
```

## 2. And for Coimbatore?

31 orders

| orders_count |
| --- |
| 31 |

```sql
SELECT COUNT(DISTINCT o.order_id) AS orders_count FROM orders o JOIN customers c ON o.customer_id = c.customer_id WHERE c.city = 'Coimbatore'
```

## 3. How many customers are registered in total?

20 customers

| customers_count |
| --- |
| 20 |

```sql
SELECT COUNT(DISTINCT customer_id) AS customers_count FROM customers
```

## 4. How many orders are there for each status across all cities?

status: cancelled, orders count: 30 · status: delivered, orders count: 142 · status: shipped, orders count: 28

| status | orders_count |
| --- | --- |
| cancelled | 30 |
| delivered | 142 |
| shipped | 28 |

```sql
SELECT o.status, COUNT(DISTINCT o.order_id) AS orders_count FROM orders o JOIN customers c ON o.customer_id = c.customer_id GROUP BY o.status
```

## 5. Which city has the most orders across all statuses?

city: Trichy, orders count: 65

| city | orders_count |
| --- | --- |
| Trichy | 65 |

```sql
SELECT c.city, COUNT(DISTINCT o.order_id) AS orders_count FROM customers c JOIN orders o ON c.customer_id = o.customer_id GROUP BY c.city ORDER BY COUNT(DISTINCT o.order_id) DESC, c.city ASC LIMIT 1
```

## 6. Which three products have the highest list prices?

name: Laptop, price: 48000 · name: Printer, price: 11000 · name: Monitor, price: 9500

| name | price |
| --- | --- |
| Laptop | 48000 |
| Printer | 11000 |
| Monitor | 9500 |

```sql
SELECT p.name, p.price FROM products p ORDER BY p.price DESC, p.name ASC LIMIT 3
```

## 7. How many orders were placed in January 2026, including cancelled orders?

16 orders

| orders_count |
| --- |
| 16 |

```sql
SELECT COUNT(DISTINCT o.order_id) AS orders_count FROM orders o WHERE o.order_date LIKE '2026-01%'
```

## 8. Which three products have the most units in delivered orders? Sort ties by product name.

name: Keyboard, units: 70 · name: Webcam, units: 70 · name: Mouse, units: 65

| name | units |
| --- | --- |
| Keyboard | 70 |
| Webcam | 70 |
| Mouse | 65 |

```sql
SELECT p.name, SUM(i.quantity) AS units FROM products p JOIN order_items i ON p.product_id = i.product_id JOIN orders o ON i.order_id = o.order_id WHERE o.status = 'delivered' GROUP BY p.product_id ORDER BY SUM(i.quantity) DESC, p.name ASC LIMIT 3
```

## 9. What is the total value of all delivered orders?

total value: 4558650

| total_value |
| --- |
| 4558650 |

```sql
SELECT SUM(i.quantity * i.unit_price) AS total_value FROM order_items i JOIN orders o ON i.order_id = o.order_id WHERE o.status = 'delivered'
```

## 10. How many different customers in Chennai placed at least one delivered order?

5 customers

| COUNT(DISTINCT c.customer_id) |
| --- |
| 5 |

```sql
SELECT COUNT(DISTINCT c.customer_id) FROM customers c JOIN orders o ON c.customer_id = o.customer_id WHERE o.status = 'delivered' AND c.city = 'Chennai'
```
