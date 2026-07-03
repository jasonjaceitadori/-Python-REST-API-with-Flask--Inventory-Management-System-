# Inventory Management System

Flask REST API for inventory CRUD operations with external product import via DummyJSON.

## Setup

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python run.py          # starts at http://localhost:5001
pytest -v              # run tests
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/inventory` | List all items |
| GET | `/api/inventory/<id>` | Get one item |
| POST | `/api/inventory` | Create item (body: `{"name", "quantity?", "price?", "category?"}`) |
| PATCH | `/api/inventory/<id>` | Partial update |
| DELETE | `/api/inventory/<id>` | Delete item |
| GET | `/api/external/fetch` | Fetch 30 products from DummyJSON |
| POST | `/api/external/add` | Add external product to inventory |
| GET | `/api/external/ui` | Browser UI for external import |

## CLI Examples

```bash
# List inventory
curl http://localhost:5001/api/inventory

# Create item
curl -X POST http://localhost:5001/api/inventory \
  -H "Content-Type: application/json" \
  -d '{"name":"Monitor","quantity":10,"price":299.99,"category":"Electronics"}'

# Update item
curl -X PATCH http://localhost:5001/api/inventory/1 \
  -H "Content-Type: application/json" \
  -d '{"price":899.99}'

# Delete item
curl -X DELETE http://localhost:5001/api/inventory/3

# Fetch external products
curl http://localhost:5001/api/external/fetch

# Add external product to inventory
curl -X POST http://localhost:5001/api/external/add \
  -H "Content-Type: application/json" \
  -d '{"title":"iPhone 9","price":549,"category":"smartphones"}'
```

## Structure

```
├── app/__init__.py   # Flask factory
├── app/routes.py     # All routes & in-memory DB
├── tests/test_routes.py
├── run.py            # Entry point
└── requirements.txt
