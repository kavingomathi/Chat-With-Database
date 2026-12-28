"""Additional checks requiring the real local model."""
from chat import Chat, query

chat = Chat()
assert 'Which Kumar' in chat.ask('How many orders did Kumar place?')['answer']
for session, question, reference in [
    (chat, 'The one from Chennai.', 'SELECT count(*) FROM orders WHERE customer_id=1'),
    (Chat(), 'Count the products in the catalog.', 'SELECT count(*) FROM products'),
    (Chat(), 'How many purchases were shipped?', "SELECT count(*) FROM orders WHERE status='shipped'"),
    (Chat(), 'Count orders from Salem.', "SELECT count(*) FROM orders JOIN customers USING(customer_id) WHERE city='Salem'")
]:
    result = session.ask(question)
    print(question, result, flush=True)
    assert result.get('rows') == query(reference)[1]
