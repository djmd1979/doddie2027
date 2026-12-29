from app import create_app

app = create_app()
if not app.config["SECRET_KEY"] or not app.config["PASSWORD_HASH"]:
    raise RuntimeError("Set SECRET_KEY and PASSWORD_HASH in .env before starting the site.")
