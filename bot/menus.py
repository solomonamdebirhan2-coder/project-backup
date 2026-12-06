
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

class MenuBuilder:
    """
    Builds Telegram inline keyboards for the registrar bot.
    Handles layout rendering based on user roles (student, admin, unlinked).
    """
    
    # Callback data constants for easy routing in your handlers
    PROFILE = "profile:view"
    REGISTRATION = "reg:menu"
    ACADEMIC_INFO = "acad:menu"
    REQUESTS = "req:menu"
    CAMPUS_INFO = "nav:campus_info"
    
    REVIEW_REQUESTS = "admin:requests"
    MANAGE_COURSES = "admin:courses"
    BROADCAST = "admin:broadcast"
    
    AUTH_LINK = "auth:link"
    COURSE_REGISTRATION = "reg:register"
    ADD_DROP_COURSE = "reg:adddrop"
    REGISTRATION_SLIP = "reg:slip"
    MY_SCHEDULE = "acad:schedule"
    GRADE_REPORT = "acad:grades"
    CURRICULUM_AND_CHECKLIST = "acad:checklist"
    WITHDRAWAL_REQUEST = "req:withdrawal"
    RE_EXAM_REQUEST = "req:reexam"
    MAKEUP_REQUEST = "req:makeup"
    COMPLAINT_REQUEST = "req:complaint"
    MY_REQUESTS = "req:mine"
    MAIN_MENU = "nav:main"
    BACK = "nav:back"

    @staticmethod
    def get_main_menu(role: str) -> InlineKeyboardMarkup:
        """Constructs the Tier 1 Main Menu based on the user's role."""
        if role == "admin":
            keyboard = [
                [InlineKeyboardButton("📋 Review Requests", callback_data=MenuBuilder.REVIEW_REQUESTS)],
                [InlineKeyboardButton("📚 Manage Courses", callback_data=MenuBuilder.MANAGE_COURSES)],
                [InlineKeyboardButton("📢 Broadcast", callback_data=MenuBuilder.BROADCAST)]
            ]
        elif role == "student":
            keyboard = [
                [InlineKeyboardButton("👤 My Profile", callback_data=MenuBuilder.PROFILE)],
                [InlineKeyboardButton("📝 Registration", callback_data=MenuBuilder.REGISTRATION)],
                [InlineKeyboardButton("📊 Academic Info", callback_data=MenuBuilder.ACADEMIC_INFO)],
                [InlineKeyboardButton("📥 Requests", callback_data=MenuBuilder.REQUESTS)],
               
            ]
        else:
            # Fallback for unlinked or guest users
            keyboard = [
                [InlineKeyboardButton("🔗 Link My Account", callback_data=MenuBuilder.AUTH_LINK)]
            ]
            
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_registration_menu() -> InlineKeyboardMarkup:
        """Constructs the Tier 2 Registration Menu."""
        keyboard = [
            [InlineKeyboardButton("📄 Course Registration", callback_data=MenuBuilder.COURSE_REGISTRATION)],
            [InlineKeyboardButton("📝 Add/Drop Course", callback_data=MenuBuilder.ADD_DROP_COURSE)],
            [InlineKeyboardButton(" Registration Slip", callback_data=MenuBuilder.REGISTRATION_SLIP)],
            [InlineKeyboardButton("🔙 Back", callback_data=MenuBuilder.BACK)],
            [InlineKeyboardButton("🔙Back to  Main menu", callback_data=MenuBuilder.MAIN_MENU)]
        ]
        return InlineKeyboardMarkup(keyboard)
    @staticmethod
    def get_academic_info_menu() -> InlineKeyboardMarkup:
        """Constructs the Tier 2 Academic Info Menu."""
        keyboard = [
            [InlineKeyboardButton("📊 Grade Report", callback_data=MenuBuilder.GRADE_REPORT)],
            [InlineKeyboardButton("🗓️ My Schedule", callback_data=MenuBuilder.MY_SCHEDULE)],
            [InlineKeyboardButton("📋 Curriculum & Checklist", callback_data=MenuBuilder.CURRICULUM_AND_CHECKLIST)],
            [InlineKeyboardButton("🔙 Back", callback_data=MenuBuilder.BACK)],
            [InlineKeyboardButton("🔙Back to  Main menu", callback_data=MenuBuilder.MAIN_MENU)]
        ]
        return InlineKeyboardMarkup(keyboard)
    @staticmethod
    def get_requests_menu() -> InlineKeyboardMarkup:
        """Constructs the Tier 2 Requests Menu."""
        keyboard = [
            [InlineKeyboardButton("📥 Withdrawal Request", callback_data=MenuBuilder.WITHDRAWAL_REQUEST)],
            [InlineKeyboardButton("📝 Re-Exam Request", callback_data=MenuBuilder.RE_EXAM_REQUEST)],
            [InlineKeyboardButton("📝 Makeup Request", callback_data=MenuBuilder.MAKEUP_REQUEST)],
            [InlineKeyboardButton("📤 Complaint", callback_data=MenuBuilder.COMPLAINT_REQUEST)],
            [InlineKeyboardButton("📜 My Requests", callback_data=MenuBuilder.MY_REQUESTS)],
            [InlineKeyboardButton("🔙 Back", callback_data=MenuBuilder.BACK)],
            [InlineKeyboardButton("🔙Back to  Main menu", callback_data=MenuBuilder.MAIN_MENU)]
        ]
        return InlineKeyboardMarkup(keyboard)
    @staticmethod
    def get_admin_menu() -> InlineKeyboardMarkup:
        """Constructs the Tier 2 Admin Menu."""
        keyboard = [
            [InlineKeyboardButton("📋 Review Requests", callback_data=MenuBuilder.REVIEW_REQUESTS)],
            [InlineKeyboardButton("📚 Manage Courses", callback_data=MenuBuilder.MANAGE_COURSES)],
            [InlineKeyboardButton("📢 Broadcast", callback_data=MenuBuilder.BROADCAST)],
            [InlineKeyboardButton("🔙 Back", callback_data=MenuBuilder.BACK)],
            [InlineKeyboardButton("🔙Back to  Main menu", callback_data=MenuBuilder.MAIN_MENU)]
        ]
        return InlineKeyboardMarkup(keyboard)
    @staticmethod
    def get_broadcast_menu() -> InlineKeyboardMarkup:
        """Constructs the Tier 2 Broadcast Menu."""
        keyboard = [
            [InlineKeyboardButton("📢 Send Announcement", callback_data=MenuBuilder.BROADCAST)],
            [InlineKeyboardButton("🔙 Back", callback_data=MenuBuilder.BACK)],
            [InlineKeyboardButton("🔙Back to  Main menu", callback_data=MenuBuilder.MAIN_MENU)]
        ]
        return InlineKeyboardMarkup(keyboard)
if __name__ == "__main__":
    print("--- Testing Main Menus ---")
    for role in ("student", "admin", None):
        print(role, "->")
        for row in MenuBuilder.get_main_menu(role).inline_keyboard:
            print("   ", [(b.text, b.callback_data) for b in row])
            
    print("\n--- Testing Submenus ---")
    submenus = {
        "Registration": MenuBuilder.get_registration_menu(),
        "Academic Info": MenuBuilder.get_academic_info_menu(),
        "Requests": MenuBuilder.get_requests_menu(),
        "Admin": MenuBuilder.get_admin_menu(),
        "Broadcast": MenuBuilder.get_broadcast_menu()
    }
    for name, menu in submenus.items():
        print(f"{name} Menu:")
        for row in menu.inline_keyboard:
            print("   ", [(b.text, b.callback_data) for b in row])
            