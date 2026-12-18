import argparse
import getpass
import sys

from sqlmodel import Session, select

from app.db import engine, create_db_and_tables
from app.models import User
from app.security import hash_password


def create_admin() -> None:
    create_db_and_tables()          # works even on a fresh, empty database
    with Session(engine) as session:
        username = input("Username: ").strip()
        if not username:
            print("Error: Username cannot be empty.")
            sys.exit(1)
        existing_user = session.exec(select(User).where(User.username == username)).first()
        if existing_user:
            print(f"Error: Username '{username}' already exists.")
            sys.exit(1)
        
        # Password check
        password = getpass.getpass("Password: ")
        password_confirm = getpass.getpass("Repeat: ")
        if password != password_confirm:
            print("Error: Passwords don't match.")
            sys.exit(1)
        if len(password) < 8:
            print("Error: Password must be at least 8 characters long.")
            sys.exit(1)

        new_user = User(username=username, password_hash=hash_password(password))
        session.add(new_user)
        session.commit()
    print(f"Admin '{username}' created.")   # username is fine to print. The password: never.


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("create-admin", help="create an admin user")
    args = parser.parse_args()

    if args.command == "create-admin":
        create_admin()

# this is like 2nd process create beside application, so we need to call main() to run the CLI
if __name__ == "__main__":
    main()