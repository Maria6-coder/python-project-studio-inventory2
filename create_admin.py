"""Create or reset the admin account: python create_admin.py"""
from getpass import getpass
from pathlib import Path
from services.auth_service import create_admin

username = input("Admin username: ")
password = getpass("Password (hidden, at least 8 characters): ")
if password != getpass("Repeat password: "):
    raise SystemExit("Passwords do not match.")
folder = Path(__file__).parent / "data"
folder.mkdir(exist_ok=True)
try:
    create_admin(folder / "admin.json", username, password)
except ValueError as error:
    raise SystemExit(str(error))
print("Admin saved. Now run: python app.py")
