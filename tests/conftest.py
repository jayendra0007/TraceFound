"""
Pytest Configuration & Fixtures
Provides utilities, fixtures, and configuration for all tests
"""

import os
import sys
import tempfile
import pytest
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.app import create_app
from backend.sqlite_wrapper import SQLiteWrapper
from werkzeug.security import generate_password_hash


@pytest.fixture(scope="session")
def app():
    """Create application for testing"""
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['WTF_CSRF_ENABLED'] = False
    return app


@pytest.fixture(scope="function")
def client(app):
    """Test client for making requests"""
    return app.test_client()


@pytest.fixture(scope="function")
def runner(app):
    """Test CLI runner"""
    return app.test_cli_runner()


@pytest.fixture(scope="function")
def db():
    """In-memory database for testing"""
    # Create temporary database
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as f:
        db_path = f.name
    
    # Initialize database
    db = SQLiteWrapper(db_path=db_path)
    
    yield db
    
    # Cleanup
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture(scope="function")
def test_user(db):
    """Create test user"""
    user_data = {
        'email': 'test@example.com',
        'username': 'testuser',
        'password_hash': generate_password_hash('TestPassword123!'),
        'role': 'user'
    }
    user_id = db.create_user(
        user_data['email'],
        user_data['password_hash'],
        user_data['username'],
        user_data['role']
    )
    return {'id': user_id, **user_data}


@pytest.fixture(scope="function")
def test_admin(db):
    """Create test admin user"""
    admin_data = {
        'email': 'admin@example.com',
        'username': 'adminuser',
        'password_hash': generate_password_hash('AdminPassword123!'),
        'role': 'admin'
    }
    admin_id = db.create_user(
        admin_data['email'],
        admin_data['password_hash'],
        admin_data['username'],
        admin_data['role']
    )
    return {'id': admin_id, **admin_data}


@pytest.fixture(scope="function")
def test_users(db):
    """Create multiple test users"""
    users = []
    for i in range(5):
        user = db.create_user(
            f'user{i}@example.com',
            generate_password_hash(f'Password{i}!'),
            f'user{i}',
            'user'
        )
        users.append({
            'id': user,
            'email': f'user{i}@example.com',
            'username': f'user{i}'
        })
    return users


@pytest.fixture(scope="function")
def test_lost_item(db, test_user):
    """Create test lost item"""
    item = db.create_lost_item(
        user_id=test_user['id'],
        title='Lost Wallet',
        description='Brown leather wallet with ID inside',
        category='Accessories',
        location='Downtown Mall',
        date_lost='2026-03-28',
        image_path='/uploads/wallet.jpg'
    )
    return item


@pytest.fixture(scope="function")
def test_found_items(db, test_user):
    """Create multiple test found items"""
    items = []
    for i in range(3):
        item = db.create_found_item(
            user_id=test_user['id'],
            title=f'Found Item {i}',
            description=f'Description for found item {i}',
            category='Electronics' if i % 2 == 0 else 'Accessories',
            location_found=f'Location {i}',
            date_found='2026-03-28',
            image_path=f'/uploads/item{i}.jpg'
        )
        items.append(item)
    return items


@pytest.fixture
def auth_headers(client, test_user):
    """Get authentication headers for test user"""
    with client.session_transaction() as sess:
        sess['user_id'] = test_user['id']
        sess['email'] = test_user['email']
    return {'Content-Type': 'application/json'}


@pytest.fixture
def admin_headers(client, test_admin):
    """Get authentication headers for test admin"""
    with client.session_transaction() as sess:
        sess['user_id'] = test_admin['id']
        sess['email'] = test_admin['email']
    return {'Content-Type': 'application/json'}


def pytest_configure(config):
    """Configure pytest with custom markers"""
    config.addinivalue_line("markers", "unit: Unit tests")
    config.addinivalue_line("markers", "integration: Integration tests")
    config.addinivalue_line("markers", "security: Security tests")
    config.addinivalue_line("markers", "performance: Performance tests")
    config.addinivalue_line("markers", "slow: Slow running tests")
