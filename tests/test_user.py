
from models.user import Student, Admin

student = Student(
    "Asres Muntaye",
    "TTBR/0038/18",
    "Artificial Intelligence",
    1,
    1,
    "A",
    "ACTIVE",
    email="asres@example.com"
)

print("\n===== STUDENT TEST =====")

print(student.full_name)
print(student.student_id)
print(student.department)
print(student.email)
print(student.telegram_id)
print(student.year)
print(student.semester)
print(student.section)
print(student.status)


print("\n===== ADMIN TEST =====")

admin = Admin(
    1,
    "Test Admin",
    ["Artificial Intelligence"],
    999888777
)

print(admin.full_name)
print(admin.admin_id)
print(admin.sections)
print(admin.telegram_id)
