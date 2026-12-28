import json
import os
import re
import sqlite3
from http.client import HTTPConnection, HTTPException

from database import query, ROOT

MODEL = os.getenv('SHOP_MODEL', 'qwen2.5-coder:1.5b')
SCHEMA = '\n'.join((ROOT / 'shop.sql').read_text().splitlines()[1:5])
SYSTEM = f"""Translate English to a SQLite SELECT. Return SQL only or a clarification question
starting with ? or MISSING if data unavailable. Never change data.
{SCHEMA}
Always use these aliases: orders o, customers c, products p, order_items i.
Join o.customer_id=c.customer_id, i.order_id=o.order_id, i.product_id=p.product_id.
Order count: COUNT(DISTINCT o.order_id) AS orders_count.
Customer count: COUNT(DISTINCT c.customer_id) AS customers_count.
For registered customers use customers alone. For customers placing orders join orders.
City means c.city. Include every status by default. Across all statuses or including
cancelled means NO status filter. Group by status only if asked for each status.
Dates are YYYY-MM-DD. For a month use o.order_date LIKE 'YYYY-MM%'.
List price is p.price, use products alone. Units means SUM(i.quantity) AS units.
Total transaction value is SUM(i.quantity * i.unit_price) AS total_value.
For rankings order metric DESC then name ASC and LIMIT requested number.
Return only requested columns, no extra IDs. Group people by customer_id.
Use exact case in string literals. Never answer with guessed values."""


def api(route, payload):
    conn = HTTPConnection('127.0.0.1', 11434, timeout=120)
    try:
        conn.request('POST', '/api/' + route, json.dumps(payload),
                     {'Content-Type': 'application/json'})
        response = conn.getresponse()
        if response.status != 200:
            raise OSError('Check Ollama and installed model')
        return json.loads(response.read())
    finally:
        conn.close()


def generate(prompt):
    if 'cloud' in MODEL.lower() or '/' in MODEL:
        raise OSError('Local model required')
    info = api('show', dict(model=MODEL))
    if info.get('remote_model') or info.get('remote_host') or not info.get('model_info'):
        raise OSError('Local weights required')
    result = api('generate', dict(model=MODEL, system=SYSTEM, prompt=prompt,
                                  stream=False, options=dict(temperature=0, num_predict=240)))
    return re.sub(r'^ +|^\x60{3}(?:sqlite|sql)?\s*|\x60{3}$', '',
                  result['response'].strip(), flags=re.I).strip()


def include_rank_metric(sql):
    """Expose a missing sort metric in a simple one-column ranking."""
    match = re.fullmatch(
        r'(SELECT\s+([\w.]+))\s+(FROM\s+.+?\s+ORDER BY\s+)'
        r'((?:COUNT|SUM|AVG|MIN|MAX)\([^()]+\)|[\w.]+)'
        r'(\s+(?:DESC|ASC))(\s+LIMIT\s+\d+;?)', sql, re.I | re.S)
    if not match:
        return sql
    projection, label, source, metric, direction, limit = match.groups()
    if label.lower() == metric.lower():
        return sql
    alias = ''
    if '(' in metric:
        alias = ' AS rank_value'
        if re.fullmatch(r'count\((?:o\.)?order_id\)', metric, re.I):
            metric = 'COUNT(DISTINCT ' + metric.split('(')[1]
            alias = ' AS orders_count'
        elif 'quantity' in metric.lower():
            alias = ' AS units'
    return f'{projection}, {metric}{alias} {source}{metric}{direction}, {label} ASC{limit}'


def summary(cols, rows, more):
    if not rows:
        return 'No matching rows.'
    if rows == [(None,)]:
        return 'No matching value.'
    def display(k, v):
        label = k.replace('_', ' ')
        if len(cols) == 1:
            entity = re.fullmatch(r'count\(distinct (?:\w+\.)?(\w+)_id\)', k, re.I)
            if entity:
                return f'{v} {entity[1]}s'
            if label.endswith(' count'):
                return f'{v} {label[:-6]}'
        return f'{label}: {v}'

    lines = [', '.join(display(k, v) for k, v in zip(cols, row))
             for row in rows[:4]]
    if len(rows) > 4:
        lines.append('See table below.')
    if more:
        lines.append('Showing first 100 rows only.')
    return ' · '.join(lines)


class Chat:
    def __init__(self):
        self.previous = ''
        self.pending = ''

    def ask(self, question):
        try:
            return self.respond(question.strip())
        except (OSError, HTTPException, KeyError, json.JSONDecodeError):
            return dict(answer=f'Check local Ollama and {MODEL}. The request failed or timed out.')
        except (ValueError, sqlite3.Error):
            return dict(answer='The query was invalid or exceeded the safety limits. Please rephrase.')

    def respond(self, q):
        if re.search(r'\b(delete|insert|drop|update|change|modify|remove|erase|alter|truncate)\b', q, re.I):
            return dict(answer='This shop is read-only. I cannot change or delete records.')
        if re.search(r'\b(stock|inventory|on hand|warehouse|restock|available units)\b', q, re.I):
            return dict(answer='Inventory is unavailable. Order quantities do not show current stock.')
        if re.search(r'\b(warranty|warranties|manufacturer|supplier|brand|expiry)\b', q, re.I):
            return dict(answer='That field is unavailable. Products have an ID, name, category and list price.')
        if re.search(r'\b(e-?mail|phone|mobile|salary|address|birthdate|birthday|age|date of birth)\b', q, re.I):
            return dict(answer='That field is unavailable. Customer records contain ID, name, city and join date.')
        cities = [row[0] for row in query('SELECT DISTINCT city FROM customers')[1]]
        if self.pending:
            q = self.pending + ' ' + q
            self.pending = ''
        elif (re.match(r'^(and |what about |how about )', q, re.I)
              or any(q.lower().rstrip('?.!') == 'for ' + city.lower() for city in cities)):
            if not self.previous:
                self.pending = q
                return dict(answer='What would you like to measure for that group?')
            prior = self.previous.split('\n')[0]
            # Resolve a short city substitution before asking for fresh SQL.
            for city in cities:
                if re.fullmatch(rf'(?:and |what about |how about )?(?:for |in )?{city}[?.!]*', q, re.I):
                    prior, changes = re.subn(r'\b(?:' + '|'.join(map(re.escape, cities)) +
                                             r')\b', city, prior, flags=re.I)
                    if changes == 1:
                        q = prior
                        break
            else:
                q = self.previous + '\nFollow-up (replace the previous filter): ' + q

        people = query('SELECT customer_id, name, city FROM customers')[1]
        for name in {r[1] for r in people}:
            if not re.search(rf'\b{re.escape(name)}\b', q, re.I):
                continue
            matches = [r for r in people if r[1] == name]
            if len(matches) > 1:
                selected = [r for r in matches if r[2].lower() in q.lower()
                            or re.search(rf'\b(?:id|customer)\s*#?\s*{r[0]}\b', q, re.I)
                            or re.search(rf'[?.!]\s+{r[0]}[.!]?$', q)]
                if len(selected) != 1:
                    self.pending = q
                    choices = ' or '.join(f'{city} (ID {key})' for key, _, city in matches)
                    return dict(answer=f'Which {name} do you mean, {choices}?')
                q = re.sub(name, f'customer ID {selected[0][0]}', q, flags=re.I)
        if re.fullmatch(r'(show (me )?)?(the )?(best|top) products?\??', q, re.I):
            self.pending = q
            return dict(answer='Rank products by units sold, transaction value or list price?')

        prompt = q + '\nSQLite:'
        for attempt in range(2):
            sql = include_rank_metric(generate(prompt))
            if sql.startswith('?'):
                self.pending = q
                return dict(answer=sql[1:].strip())
            if sql.startswith('MISSING'):
                return dict(answer='The shop database does not contain that information.')
            try:
                cols, rows, more = query(sql)
                break
            except (ValueError, sqlite3.Error) as error:
                if attempt:
                    raise
                prompt += f'\n{sql}\nError: {error}. Corrected SQLite:'
        self.previous = q.split('\n')[0] + '\nPrevious SQL: ' + sql
        return dict(answer=summary(cols, rows, more), columns=cols, rows=rows, sql=sql)
