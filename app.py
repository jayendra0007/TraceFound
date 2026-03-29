import os

from backend.app import create_app


if __name__ == "__main__":
    result = create_app()
    
    # Handle both app and socketio being returned
    if isinstance(result, tuple):
        app, socketio = result
        if os.environ.get("FLASK_ENV") == "production":
            socketio.run(app, host="0.0.0.0", port=5000, debug=False)
        else:
            socketio.run(app, debug=True)
    else:
        app = result
        if os.environ.get("FLASK_ENV") == "production":
            from waitress import serve
            serve(app, host="0.0.0.0", port=5000)
        else:
            app.run(debug=True)
