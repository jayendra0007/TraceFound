from app import create_app, _get_db

app = create_app()
with app.app_context():
    db = _get_db()
    tables = db.execute('SELECT name FROM sqlite_master WHERE type="table" ORDER BY name').fetchall()
    print("Database tables:")
    for row in tables:
        print(f'  - {row[0]}')
