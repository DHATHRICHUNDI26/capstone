from datetime import datetime, timezone
from getpass import getpass
from app.core.database import SessionLocal
from app.models import Role, User
from app.core.security import get_password_hash
db = SessionLocal()
try:
    print("INITIAL ADMIN ACCOUNT CREATION")
    print("-" * 35)
    full_name = input("Admin full name: ").strip()
    email = input("Admin email: ").strip().lower()
    if not full_name or not email:
        raise ValueError("Name and email are required.")
    if db.query(User).filter(User.email == email).first():
        raise ValueError("A user with this email already exists.")
    admin_role = db.query(Role).filter(Role.name == "Admin").first()
    if not admin_role:
        raise ValueError("Admin role does not exist.")
    password = getpass("Admin password: ")
    confirm_password = getpass("Confirm password: ")
    if not password:
        raise ValueError("Password cannot be empty.")
    if password != confirm_password:
        raise ValueError("Passwords do not match.")
    now = datetime.now(timezone.utc)
    admin = User(
        full_name=full_name,
        email=email,
        password_hash=get_password_hash(password),
        role_id=admin_role.id,
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    print("\nADMIN ACCOUNT CREATED SUCCESSFULLY")
    print("User ID:", admin.id)
    print("Name:", admin.full_name)
    print("Email:", admin.email)
    print("Role:", admin.role.name)
    print("Active:", admin.is_active)
except Exception:
    db.rollback()
    raise
finally:
    db.close()
