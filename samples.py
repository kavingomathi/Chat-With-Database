from chat import Chat, MODEL, ROOT

QUESTIONS = [
    "How many orders came from Chennai?",
    "And for Coimbatore?",
    "How many customers are registered in total?",
    "How many orders are there for each status across all cities?",
    "Which city has the most orders across all statuses?",
    "Which three products have the highest list prices?",
    "How many orders were placed in January 2026, including cancelled orders?",
    "Which three products have the most units in delivered orders? Sort ties by product name.",
    "What is the total value of all delivered orders?",
    "How many different customers in Chennai placed at least one delivered order?",
]


def table_line(row):
    return '| ' + ' | '.join(map(str, row)) + ' |'


def run():
    expected = [[(57,)], [(31,)], [(20,)],
                [('cancelled', 30), ('delivered', 142), ('shipped', 28)],
                [('Trichy', 65)], [('Laptop', 48000), ('Printer', 11000), ('Monitor', 9500)],
                [(16,)], [('Keyboard', 70), ('Webcam', 70), ('Mouse', 65)],
                [(4558650,)], [(5,)]]
    lines = ['# Shop questions', '', 'Local Ollama model — ' + MODEL, '']
    failures = []
    for n, q in enumerate(QUESTIONS, 1):
        if n != 2:
            chat = Chat()
        r = chat.ask(q)
        print(n, r, flush=True)
        rows = r.get('rows', [])
        if (sorted(rows) if n == 4 else rows) != expected[n - 1]:
            failures.append(n)
            continue
        lines.extend([f'## {n}. {q}', '', r['answer'], '', table_line(r['columns']),
                      table_line(['---'] * len(r['columns'])), *map(table_line, rows),
                      '', '```sql', r['sql'], '```', ''])
    if failures:
        raise SystemExit(f'Check results for {failures}')
    (ROOT / 'SAMPLE_ANSWERS.md').write_text('\n'.join(lines), encoding='utf8')


if __name__ == '__main__':
    run()
