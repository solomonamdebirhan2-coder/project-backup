
from database.database import Database
from services.auth_service import AuthService

db = Database("tests/auth_test.db")
db.create_tables()

auth = AuthService(db)

print("\n===== UNKNOWN STUDENT TEST =====")

result = auth.request_verification_code("UNKNOWN/999")

print("Verification request result:", result)
print("Explanation:", auth.last_status)

print("\n===== INVALID STUDENT ID TEST =====")

result = auth.request_verification_code("")

print("Verification request result:", result)
print("Explanation:", auth.last_status)

db.close()
