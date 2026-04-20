import os
from app import create_app, db
from app.models import Member, Bill, SplitRatio, BillSplit
from config import Config

app = create_app(Config)


@app.shell_context_processor
def make_shell_context():
    return dict(db=db, Member=Member, Bill=Bill, SplitRatio=SplitRatio, BillSplit=BillSplit)


@app.cli.command()
def initdb():
    """Initialize the database."""
    db.create_all()
    print('Database initialized.')


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        upload_folder = app.config.get('UPLOAD_FOLDER')
        if upload_folder and not os.path.exists(upload_folder):
            os.makedirs(upload_folder)
    app.run(debug=True, host='0.0.0.0', port=5001)
