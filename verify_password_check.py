from werkzeug.security import check_password_hash

from app import create_app
from app.models import User
from extensions import db


app = create_app("dev")

if __name__ == "__main__":
    with app.app_context():
        user = db.session.get(User, 1)
        if user is None:
            raise RuntimeError("Expected demo user with id=1")

        # Synthetic test credentials for the local demo account only.
        print(check_password_hash(user.password_hash, "Synthetic demo password!"))
        print(check_password_hash(user.password_hash, "definitely-wrong-password"))
