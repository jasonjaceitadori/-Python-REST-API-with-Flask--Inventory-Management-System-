"""Comprehensive test suite for the Inventory Management System API."""

import json
import pytest
from app import create_app
from app.routes import inventory


@pytest.fixture
def app():
    application = create_app(testing=True)
    return application


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def reset_inventory():
    original = list(inventory)
    yield
    inventory.clear()
    inventory.extend(original)


def assert_item_shape(item, has_id=True):
    assert isinstance(item, dict)
    assert 'name' in item
    assert 'quantity' in item
    assert 'price' in item
    assert 'category' in item
    if has_id:
        assert 'id' in item


class TestGetInventory:
    def test_list_all_items(self, client):
        resp = client.get('/api/inventory')
        assert resp.status_code == 200
        data = resp.get_json()
        assert isinstance(data, list)
        assert len(data) >= 3
        for item in data:
            assert_item_shape(item)

    def test_returns_list(self, client):
        resp = client.get('/api/inventory')
        assert isinstance(resp.get_json(), list)


class TestGetItem:
    def test_get_existing_item(self, client):
        resp = client.get('/api/inventory/1')
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['id'] == 1
        assert data['name'] == 'Laptop'

    def test_get_nonexistent_item(self, client):
        resp = client.get('/api/inventory/9999')
        assert resp.status_code == 404
        assert resp.get_json()['error'] == 'Item not found'

    def test_get_invalid_id_type(self, client):
        resp = client.get('/api/inventory/abc')
        assert resp.status_code == 404


class TestCreateItem:
    @pytest.mark.usefixtures('reset_inventory')
    def test_create_valid_item(self, client):
        payload = {'name': 'Monitor', 'quantity': 15, 'price': 299.99, 'category': 'Electronics'}
        resp = client.post('/api/inventory', data=json.dumps(payload), content_type='application/json')
        assert resp.status_code == 201
        data = resp.get_json()
        assert_item_shape(data)
        assert data['name'] == 'Monitor'

    @pytest.mark.usefixtures('reset_inventory')
    def test_create_missing_name(self, client):
        resp = client.post('/api/inventory', data=json.dumps({'quantity': 5}), content_type='application/json')
        assert resp.status_code == 400
        assert 'name' in resp.get_json()['error']

    @pytest.mark.usefixtures('reset_inventory')
    def test_create_assigns_incrementing_ids(self, client):
        ids = []
        for name in ['A', 'B', 'C']:
            resp = client.post('/api/inventory', data=json.dumps({'name': name}), content_type='application/json')
            ids.append(resp.get_json()['id'])
        assert ids == [ids[0], ids[0] + 1, ids[0] + 2]


class TestUpdateItem:
    @pytest.mark.usefixtures('reset_inventory')
    def test_update_name(self, client):
        resp = client.patch('/api/inventory/1', data=json.dumps({'name': 'Gaming Laptop'}), content_type='application/json')
        assert resp.status_code == 200
        assert resp.get_json()['name'] == 'Gaming Laptop'

    @pytest.mark.usefixtures('reset_inventory')
    def test_update_nonexistent_item(self, client):
        resp = client.patch('/api/inventory/9999', data=json.dumps({'name': 'Ghost'}), content_type='application/json')
        assert resp.status_code == 404

    @pytest.mark.usefixtures('reset_inventory')
    def test_update_non_json_body(self, client):
        resp = client.patch('/api/inventory/1', data='not json', content_type='text/plain')
        assert resp.status_code == 400


class TestDeleteItem:
    @pytest.mark.usefixtures('reset_inventory')
    def test_delete_existing_item(self, client):
        resp = client.delete('/api/inventory/3')
        assert resp.status_code == 200
        assert resp.get_json()['message'] == 'Item deleted'
        get_resp = client.get('/api/inventory/3')
        assert get_resp.status_code == 404

    @pytest.mark.usefixtures('reset_inventory')
    def test_delete_nonexistent_item(self, client):
        resp = client.delete('/api/inventory/9999')
        assert resp.status_code == 404


class TestExternalFetch:
    def test_fetch_endpoint_exists(self, client):
        resp = client.get('/api/external/fetch')
        assert resp.status_code in (200, 502)
        if resp.status_code == 200:
            data = resp.get_json()
            assert 'products' in data
            assert len(data['products']) > 0


class TestExternalAdd:
    @pytest.mark.usefixtures('reset_inventory')
    def test_add_valid_external_product(self, client):
        payload = {'title': 'External Widget', 'price': 14.99, 'category': 'Gadgets'}
        resp = client.post('/api/external/add', data=json.dumps(payload), content_type='application/json')
        assert resp.status_code == 201
        data = resp.get_json()
        assert data['name'] == 'External Widget'
        assert data['price'] == 14.99
        assert data['quantity'] == 1

    @pytest.mark.usefixtures('reset_inventory')
    def test_add_external_product_missing_title(self, client):
        resp = client.post('/api/external/add', data=json.dumps({'price': 9.99}), content_type='application/json')
        assert resp.status_code == 400
        assert 'title' in resp.get_json()['error']


class TestExternalUi:
    def test_ui_returns_html(self, client):
        resp = client.get('/api/external/ui')
        assert resp.status_code == 200
        assert resp.content_type.startswith('text/html')


class TestHome:
    def test_home_returns_endpoints(self, client):
        resp = client.get('/')
        assert resp.status_code == 200
        data = resp.get_json()
        assert 'message' in data
        assert 'endpoints' in data
