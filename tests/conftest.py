import os

# Flask-SQLAlchemy chooses the database while app.py is being imported.
os.environ["JOURNAL_DATABASE_URI"] = "sqlite://"
