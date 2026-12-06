from telegram import InlineKeyboardButton, InlineKeyboardMarkup

class MenuBuilder:
    """
    Builds Telegram inline keyboards for the registrar bot.
    Handles layout rendering based on user roles (student, admin, unlinked).
    """
    
    # Callback data constants for routing
    PROFILE = "profile:view"
    REGISTRATION = "reg:menu"
    ACADEMIC_INFO = "acad:menu"
    REQUESTS = "req:menu"
    CAMPUS_INFO = "nav:campus_info"
    
    # Admin constants
    REVIEW_REQUESTS = "admin:requests"
    MANAGE_COURSES = "admin:courses"
    BROADCAST = "admin:broadcast"
    BROADCAST_TRIGGER = "admin:broadcast:trigger"
    
    # Admin action callback prefixes (for dynamic request routing)
    ADMIN_INSPECT_PREFIX = "admin:inspect:"
    ADMIN_APPROVE_PREFIX = "admin:approve:"
    ADMIN_REJECT_PREFIX = "admin:reject:"
    ADMIN_INFO_PREFIX = "admin:info:"
    
    AUTH_LINK = "auth:link"
    
    # Registration sub-actions
    COURSE_REGISTRATION = "reg:register"
    ADD_DROP_COURSE = "reg:adddrop"
    COURSE_ENROLL_MENU = "registration:enroll_menu"
    COURSE_DROP_MENU = "registration:drop_menu"
    REGISTRATION_SLIP = "reg:slip"
    
    # Academic sub-actions
    MY_SCHEDULE = "acad:schedule"
    GRADE_REPORT = "acad:grades"
    CURRICULUM_AND_CHECKLIST = "acad:checklist"
    
    # Request sub-actions
    WITHDRAWAL_REQUEST = "req:withdrawal"
    RE_EXAM_REQUEST = "req:reexam"
    MAKEUP_REQUEST = "req:makeup"
    COMPLAINT_REQUEST = "req:complaint"
    MY_REQUESTS = "req:mine"
    
    MAIN_MENU = "nav:main"
    BACK = "nav:back"
    # Course management prefixes
    ADMIN_COURSE_INSPECT_PREFIX = "admin:course:inspect:"
    ADMIN_COURSE_TOGGLE_PREFIX = "admin:course:toggle:"
    ADMIN_COURSE_CAPACITY_PREFIX = "admin:course:cap:"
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
                [InlineKeyboardButton("ℹ️ Campus Info", callback_data=MenuBuilder.CAMPUS_INFO)]
            ]
        else:
            keyboard = [
                [InlineKeyboardButton("🔗 Link My Account", callback_data=MenuBuilder.AUTH_LINK)]
            ]
            
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_registration_menu() -> InlineKeyboardMarkup:
        """Constructs the Tier 2 Registration Menu with distinct options."""
        keyboard = [
            [InlineKeyboardButton("📄 Course Registration", callback_data=MenuBuilder.COURSE_REGISTRATION)],
            [InlineKeyboardButton("📝 Add/Drop Course", callback_data=MenuBuilder.ADD_DROP_COURSE)],
            [InlineKeyboardButton("📋 Registration Slip", callback_data=MenuBuilder.REGISTRATION_SLIP)],
            [InlineKeyboardButton("🔙 Back to Main Menu", callback_data=MenuBuilder.MAIN_MENU)]
        ]
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_add_drop_menu() -> InlineKeyboardMarkup:
        """Constructs the combined Add/Drop adjustment submenu hub."""
        keyboard = [
            [InlineKeyboardButton("➕ Enroll in an Extra Course", callback_data=MenuBuilder.COURSE_ENROLL_MENU)],
            [InlineKeyboardButton("❌ Drop an Active Course", callback_data=MenuBuilder.COURSE_DROP_MENU)],
            [InlineKeyboardButton("« Back to Registration", callback_data=MenuBuilder.REGISTRATION)]
        ]
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_academic_info_menu() -> InlineKeyboardMarkup:
        """Constructs the Tier 2 Academic Info Menu."""
        keyboard = [
            [InlineKeyboardButton("📊 Grade Report", callback_data=MenuBuilder.GRADE_REPORT)],
            [InlineKeyboardButton("🗓️ My Schedule", callback_data=MenuBuilder.MY_SCHEDULE)],
            [InlineKeyboardButton("📋 Curriculum & Checklist", callback_data=MenuBuilder.CURRICULUM_AND_CHECKLIST)],
            [InlineKeyboardButton("🔙 Back to Main Menu", callback_data=MenuBuilder.MAIN_MENU)]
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
            [InlineKeyboardButton("🔙 Back to Main Menu", callback_data=MenuBuilder.MAIN_MENU)]
        ]
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_broadcast_menu() -> InlineKeyboardMarkup:
        """Constructs the Tier 2 Broadcast Menu."""
        keyboard = [
            [InlineKeyboardButton("📢 Send Announcement", callback_data=MenuBuilder.BROADCAST_TRIGGER)], # <--- Updated
            [InlineKeyboardButton("🔙 Back to Main Menu", callback_data=MenuBuilder.MAIN_MENU)]
        ]
        return InlineKeyboardMarkup(keyboard)
    @staticmethod
    def get_course_enrollment_menu(courses):
        """Generates inline buttons for each available course."""
        keyboard = []
        for course in courses:
            button_text = f"📖 {course.title} ({course.credits} Cr)"
            callback_data = f"course:enroll:{course.code}"
            keyboard.append([InlineKeyboardButton(button_text, callback_data=callback_data)])
            
        keyboard.append([InlineKeyboardButton("« Back to Registration", callback_data=MenuBuilder.REGISTRATION)])
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_course_drop_menu(registrations):
        """Generates inline buttons for active courses available to drop."""
        keyboard = []
        for reg in registrations:
            if reg.status in ("ACTIVE", "REGISTERED"):
                button_text = f"❌ Drop {reg.course_code}"
                callback_data = f"course:drop:{reg.course_code}"
                keyboard.append([InlineKeyboardButton(button_text, callback_data=callback_data)])
                
        keyboard.append([InlineKeyboardButton("« Back to Registration", callback_data=MenuBuilder.REGISTRATION)])
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_admin_requests_menu(pending_requests):
        """Generates inline buttons for pending section requests for admin review."""
        keyboard = []
        for req in pending_requests:
            req_type_clean = str(req.request_type).replace("_", " ").title()
            button_text = f"🔍 {req.request_id} ({req_type_clean}) - Sec {req.section}"
            callback_data = f"{MenuBuilder.ADMIN_INSPECT_PREFIX}{req.request_id}"
            keyboard.append([InlineKeyboardButton(button_text, callback_data=callback_data)])
            
        keyboard.append([InlineKeyboardButton("🔙 Back to Main Menu", callback_data=MenuBuilder.MAIN_MENU)])
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_admin_request_detail_menu(request_id: str) -> InlineKeyboardMarkup:
        """Constructs action triggers for inspecting/reviewing a specific student request."""
        keyboard = [
            [
                InlineKeyboardButton("✅ Approve", callback_data=f"{MenuBuilder.ADMIN_APPROVE_PREFIX}{request_id}"),
                InlineKeyboardButton("❌ Reject", callback_data=f"{MenuBuilder.ADMIN_REJECT_PREFIX}{request_id}")
            ],
            [
                InlineKeyboardButton("❓ Request Info", callback_data=f"{MenuBuilder.ADMIN_INFO_PREFIX}{request_id}")
            ],
            [
                InlineKeyboardButton("« Back to Pending Requests", callback_data=MenuBuilder.REVIEW_REQUESTS)
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    @staticmethod
    def get_admin_courses_menu(courses) -> InlineKeyboardMarkup:
        """Generates inline buttons for each department course for admin management."""
        keyboard = []
        for c in courses:
            status_icon = "🟢" if getattr(c, 'status', 'OPEN') == "OPEN" else "🔴"
            button_text = f"{status_icon} {c.code}: {c.title} ({c.enrolled}/{c.capacity})"
            callback_data = f"{MenuBuilder.ADMIN_COURSE_INSPECT_PREFIX}{c.code}"
            keyboard.append([InlineKeyboardButton(button_text, callback_data=callback_data)])
            
        keyboard.append([InlineKeyboardButton("🔙 Back to Main Menu", callback_data=MenuBuilder.MAIN_MENU)])
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_admin_course_detail_menu(course_code: str, current_status: str) -> InlineKeyboardMarkup:
        """Action panel for managing a specific course."""
        toggle_label = "🔴 Close Registration" if current_status == "OPEN" else "🟢 Open Registration"
        keyboard = [
            [
                InlineKeyboardButton(toggle_label, callback_data=f"{MenuBuilder.ADMIN_COURSE_TOGGLE_PREFIX}{course_code}"),
                InlineKeyboardButton("➕ Add 5 Seats", callback_data=f"{MenuBuilder.ADMIN_COURSE_CAPACITY_PREFIX}{course_code}")
            ],
            [
                InlineKeyboardButton("« Back to Courses", callback_data=MenuBuilder.MANAGE_COURSES)
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    @staticmethod
    def get_back_to_main_menu():
        """Returns a single back-to-main keyboard markup."""
        return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Main Menu", callback_data=MenuBuilder.MAIN_MENU)]])