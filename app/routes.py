import requests
from flask import Blueprint, jsonify, request, render_template_string

main = Blueprint('main', __name__)

# In-memory database — starts with sample items
inventory = [
    {"id": 1, "name": "Laptop", "quantity": 10, "price": 999.99, "category": "Electronics"},
    {"id": 2, "name": "Desk Chair", "quantity": 25, "price": 199.99, "category": "Furniture"},
    {"id": 3, "name": "Notebook", "quantity": 100, "price": 4.99, "category": "Stationery"},
]
next_id = 4

# ─── HTML template for the external-API UI ───────────────────────────────

EXTERNAL_API_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>External API - Fetch Products</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: system-ui, -apple-system, sans-serif;
            background: #f0f2f5;
            display: flex;
            justify-content: center;
            padding: 2rem 1rem;
        }
        .card {
            background: white;
            border-radius: 12px;
            box-shadow: 0 2px 12px rgba(0,0,0,.1);
            padding: 2rem;
            max-width: 700px;
            width: 100%;
        }
        h1 { font-size: 1.5rem; margin-bottom: .25rem; }
        p.sub { color: #666; margin-bottom: 1.5rem; font-size: .95rem; }
        .controls { display: flex; gap: .5rem; flex-wrap: wrap; margin-bottom: 1.5rem; }
        .controls button {
            padding: .6rem 1.2rem;
            border: none;
            border-radius: 8px;
            background: #1a73e8;
            color: white;
            font-weight: 600;
            cursor: pointer;
            transition: background .15s;
        }
        .controls button:hover { background: #1557b0; }
        .controls button:disabled { opacity: .6; cursor: not-allowed; }
        .status {
            background: #f8f9fa;
            border-radius: 8px;
            padding: .75rem 1rem;
            margin-bottom: 1rem;
            font-size: .9rem;
        }
        .status.success { border-left: 4px solid #34a853; }
        .status.error { border-left: 4px solid #ea4335; }
        table { width: 100%; border-collapse: collapse; font-size: .9rem; }
        th, td { text-align: left; padding: .6rem .4rem; border-bottom: 1px solid #e0e0e0; }
        th { font-weight: 600; color: #444; }
    </style>
</head>
<body>
<div class="card">
    <h1>External Products (DummyJSON)</h1>
    <p class="sub">Fetch products from <code>https://dummyjson.com/products</code> and push them into the inventory.</p>
    <div class="controls">
        <button id="fetchBtn">Fetch Products</button>
        <button id="addSelectedBtn" disabled>Add Selected to Inventory</button>
    </div>
    <div id="status" class="status">Click <strong>Fetch Products</strong> to load external products.</div>
    <table>
        <thead><tr><th><input type="checkbox" id="selectAll"></th><th>Title</th><th>Price</th><th>Category</th></tr></thead>
        <tbody id="tableBody"></tbody>
    </table>
</div>
<script>
const API_BASE = window.location.origin;
let fetchedProducts = [];
const statusEl = document.getElementById('status');
const tableBody = document.getElementById('tableBody');
const fetchBtn = document.getElementById('fetchBtn');
const addSelectedBtn = document.getElementById('addSelectedBtn');
const selectAll = document.getElementById('selectAll');

function setStatus(msg, type) {
    statusEl.textContent = msg;
    statusEl.className = 'status' + (type ? ' ' + type : '');
}

async function fetchExternal() {
    fetchBtn.disabled = true;
    setStatus('Fetching products...');
    try {
        const res = await fetch(API_BASE + '/api/external/fetch');
        const data = await res.json();
        if (!res.ok) { setStatus('Error: ' + (data.error || res.status), 'error'); return; }
        fetchedProducts = data.products;
        renderTable(fetchedProducts);
        setStatus('Fetched ' + fetchedProducts.length + ' products from DummyJSON.', 'success');
    } catch(e) {
        setStatus('Network error: ' + e.message, 'error');
    } finally {
        fetchBtn.disabled = false;
    }
}

function renderTable(products) {
    if (!products.length) { tableBody.innerHTML = '<tr><td colspan="4" style="text-align:center;padding:2rem;">No products</td></tr>'; return; }
    tableBody.innerHTML = products.map(function(p, i) { return '<tr><td><input type="checkbox" class="select-item" data-index="' + i + '"></td><td>' + p.title + '</td><td>$' + p.price + '</td><td>' + p.category + '</td></tr>'; }).join('');
    selectAll.checked = false;
    addSelectedBtn.disabled = true;
    var items = document.querySelectorAll('.select-item');
    for (var j = 0; j < items.length; j++) { items[j].addEventListener('change', updateAddButton); }
}

function updateAddButton() {
    var checked = document.querySelectorAll('.select-item:checked');
    addSelectedBtn.disabled = checked.length === 0;
}

async function addSelected() {
    var checked = document.querySelectorAll('.select-item:checked');
    var indices = Array.from(checked).map(function(cb) { return parseInt(cb.dataset.index); });
    var selected = indices.map(function(i) { return fetchedProducts[i]; });
    addSelectedBtn.disabled = true;
    setStatus('Adding ' + selected.length + ' product(s) to inventory...');
    var added = 0, errors = 0;
    for (var k = 0; k < selected.length; k++) {
        try {
            var res = await fetch(API_BASE + '/api/external/add', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(selected[k]) });
            if (res.ok) added++; else errors++;
        } catch(e) { errors++; }
    }
    setStatus('Added ' + added + ' product(s) to inventory' + (errors ? ' (' + errors + ' failed).' : '.'), 'success');
    await fetchExternal();
}

fetchBtn.addEventListener('click', fetchExternal);
addSelectedBtn.addEventListener('click', addSelected);
selectAll.addEventListener('change', function() {
    var items = document.querySelectorAll('.select-item');
    for (var i = 0; i < items.length; i++) { items[i].checked = selectAll.checked; }
    updateAddButton();
});
</script>
</body>
</html>
"""


# ─── CRUD Routes ─────────────────────────────────────────────────────────

@main.route('/')
def home():
    return jsonify({"message": "Inventory Management System API", "endpoints": {
        "GET  /api/inventory": "List all items",
        "GET  /api/inventory/<id>": "Get a single item",
        "POST /api/inventory": "Create a new item",
        "PATCH /api/inventory/<id>": "Update an item partially",
        "DELETE /api/inventory/<id>": "Delete an item",
        "GET  /api/external/fetch": "Fetch products from DummyJSON",
        "POST /api/external/add": "Add an external product to inventory",
        "GET  /api/external/ui": "User interface for external API"
    }})


@main.route('/api/inventory', methods=['GET'])
def get_inventory():
    return jsonify(inventory)


@main.route('/api/inventory/<int:item_id>', methods=['GET'])
def get_item(item_id):
    item = next((i for i in inventory if i['id'] == item_id), None)
    if item is None:
        return jsonify({"error": "Item not found"}), 404
    return jsonify(item)


@main.route('/api/inventory', methods=['POST'])
def create_item():
    global next_id
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body must be valid JSON"}), 400

    name = data.get('name')
    if not name or not isinstance(name, str) or not name.strip():
        return jsonify({"error": "Field 'name' is required and must be a non-empty string"}), 400

    try:
        quantity = int(data.get('quantity', 0))
        price = float(data.get('price', 0.0))
    except (ValueError, TypeError):
        return jsonify({"error": "Fields 'quantity' and 'price' must be numbers"}), 400

    item = {
        "id": next_id,
        "name": name.strip(),
        "quantity": quantity,
        "price": round(price, 2),
        "category": str(data.get('category', '')).strip(),
    }
    inventory.append(item)
    next_id += 1
    return jsonify(item), 201


@main.route('/api/inventory/<int:item_id>', methods=['PATCH'])
def update_item(item_id):
    item = next((i for i in inventory if i['id'] == item_id), None)
    if item is None:
        return jsonify({"error": "Item not found"}), 404

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body must be valid JSON"}), 400

    if 'name' in data:
        name = data['name']
        if not isinstance(name, str) or not name.strip():
            return jsonify({"error": "Field 'name' must be a non-empty string"}), 400
        item['name'] = name.strip()

    if 'quantity' in data:
        try:
            item['quantity'] = int(data['quantity'])
        except (ValueError, TypeError):
            return jsonify({"error": "Field 'quantity' must be a number"}), 400

    if 'price' in data:
        try:
            item['price'] = round(float(data['price']), 2)
        except (ValueError, TypeError):
            return jsonify({"error": "Field 'price' must be a number"}), 400

    if 'category' in data:
        item['category'] = str(data['category']).strip()

    return jsonify(item)


@main.route('/api/inventory/<int:item_id>', methods=['DELETE'])
def delete_item(item_id):
    global inventory
    item = next((i for i in inventory if i['id'] == item_id), None)
    if item is None:
        return jsonify({"error": "Item not found"}), 404

    inventory = [i for i in inventory if i['id'] != item_id]
    return jsonify({"message": "Item deleted", "id": item_id})


# ─── External API Routes ─────────────────────────────────────────────────

DUMMYJSON_URL = 'https://dummyjson.com/products'


@main.route('/api/external/fetch', methods=['GET'])
def fetch_external_products():
    """Fetch the first 30 products from DummyJSON and return them."""
    try:
        resp = requests.get(DUMMYJSON_URL + '?limit=30', timeout=10)
        resp.raise_for_status()
        data = resp.json()
        products = data.get('products', [])
        normalized = []
        for p in products:
            normalized.append({
                "title": p.get('title', ''),
                "price": p.get('price', 0),
                "category": p.get('category', ''),
                "thumbnail": p.get('thumbnail', ''),
                "description": p.get('description', ''),
            })
        return jsonify({"products": normalized})
    except requests.RequestException as e:
        return jsonify({"error": "Failed to fetch external products: " + str(e)}), 502


@main.route('/api/external/add', methods=['POST'])
def add_external_product():
    """Take an external product object (from the frontend) and add it to inventory."""
    global next_id
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body must be valid JSON"}), 400

    title = data.get('title', '').strip()
    if not title:
        return jsonify({"error": "External product must have a 'title'"}), 400

    try:
        price = round(float(data.get('price', 0)), 2)
    except (ValueError, TypeError):
        price = 0.0

    category = data.get('category', '').strip()

    item = {
        "id": next_id,
        "name": title,
        "quantity": 1,
        "price": price,
        "category": category,
    }
    inventory.append(item)
    next_id += 1
    return jsonify(item), 201


@main.route('/api/external/ui', methods=['GET'])
def external_api_ui():
    """Serve the HTML/JS user interface for interacting with the external API."""
    return render_template_string(EXTERNAL_API_HTML)
