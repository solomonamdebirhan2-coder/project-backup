
from telegram import Update
from telegram.ext import ContextTypes

from bot.menus import MenuBuilder


class BotHandler:
    def __init__(self, db_service=None, auth_service=None):
        self.db_service = db_service
        self.auth_service = auth_service
        self.menu_builder = MenuBuilder()

    async def start_command(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE
    ):
        """Open the student main menu."""

        context.user_data.pop("auth_step", None)

        user = update.effective_user
        markup = self.menu_builder.get_main_menu("student")

        await update.message.reply_text(
            f"Welcome, {user.first_name}! Please select an option below:",
            reply_markup=markup
        )

    async def handle_callback_query(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE
    ):
        """Route Telegram inline button clicks."""

        query = update.callback_query
        await query.answer()

        data = query.data

        # Main menu
        if data == MenuBuilder.MAIN_MENU:
            context.user_data.pop("auth_step", None)

            markup = self.menu_builder.get_main_menu("student")
            await query.edit_message_text(
                "Main Menu:",
                reply_markup=markup
            )

        # Back navigation
        elif data == MenuBuilder.BACK:
            context.user_data.pop("auth_step", None)

            markup = self.menu_builder.get_main_menu("student")
            await query.edit_message_text(
                "Main Menu:",
                reply_markup=markup
            )

        # Student profile
        elif data == MenuBuilder.PROFILE:
            await query.edit_message_text(
                "Student Profile\n\n"
                "Profile information will be connected to the database."
            )

        # Registration section
        elif data == MenuBuilder.REGISTRATION:
            markup = self.menu_builder.get_registration_menu()
            await query.edit_message_text(
                "Registration Menu:",
                reply_markup=markup
            )

        # Academic information section
        elif data == MenuBuilder.ACADEMIC_INFO:
            markup = self.menu_builder.get_academic_info_menu()
            await query.edit_message_text(
                "Academic Information:",
                reply_markup=markup
            )

        # Requests section
        elif data == MenuBuilder.REQUESTS:
            markup = self.menu_builder.get_requests_menu()
            await query.edit_message_text(
                "Requests Menu:",
                reply_markup=markup
            )

        # Course registration
        elif data == MenuBuilder.COURSE_REGISTRATION:
            await query.edit_message_text(
                "Course Registration\n\n"
                "Course registration service is not connected yet."
            )

        # Add / Drop
        elif data == MenuBuilder.ADD_DROP_COURSE:
            await query.edit_message_text(
                "Add / Drop Course\n\n"
                "Add/drop service is not connected yet."
            )

        # Registration slip
        elif data == MenuBuilder.REGISTRATION_SLIP:
            await query.edit_message_text(
                "Registration Slip\n\n"
                "Registration slip service is not connected yet."
            )

        # Schedule
        elif data == MenuBuilder.MY_SCHEDULE:
            await query.edit_message_text(
                "My Schedule\n\n"
                "Schedule service is not connected yet."
            )

        # Grades
        elif data == MenuBuilder.GRADE_REPORT:
            await query.edit_message_text(
                "Grade Report\n\n"
                "Grade service is not connected yet."
            )

        # Curriculum and checklist
        elif data == MenuBuilder.CURRICULUM_AND_CHECKLIST:
            await query.edit_message_text(
                "Curriculum and Checklist\n\n"
                "Curriculum service is not connected yet."
            )

        # Withdrawal request
        elif data == MenuBuilder.WITHDRAWAL_REQUEST:
            await query.edit_message_text(
                "Withdrawal Request\n\n"
                "Withdrawal service is not connected yet."
            )

        # Re-exam request
        elif data == MenuBuilder.RE_EXAM_REQUEST:
            await query.edit_message_text(
                "Re-Exam Request\n\n"
                "Re-exam service is not connected yet."
            )

        # Makeup request
        elif data == MenuBuilder.MAKEUP_REQUEST:
            await query.edit_message_text(
                "Makeup Request\n\n"
                "Makeup service is not connected yet."
            )

        # Complaint
        elif data == MenuBuilder.COMPLAINT_REQUEST:
            await query.edit_message_text(
                "Complaint\n\n"
                "Complaint service is not connected yet."
            )

        # My requests
        elif data == MenuBuilder.MY_REQUESTS:
            await query.edit_message_text(
                "My Requests\n\n"
                "Request history is not connected yet."
            )

        # Campus information
        elif data == MenuBuilder.CAMPUS_INFO:
            await query.edit_message_text(
                "Campus Information\n\n"
                "Library hours, transport and announcements."
            )

        # Account linking
        elif data == MenuBuilder.AUTH_LINK:
            if self.auth_service is None:
                await query.edit_message_text(
                    "Account linking is currently unavailable."
                )
                return

            context.user_data["auth_step"] = "student_id"

            await query.edit_message_text(
                "Account Linking\n\n"
                "Please enter your institutional Student ID."
            )

        # Admin: review requests
        elif data == MenuBuilder.REVIEW_REQUESTS:
            await query.edit_message_text(
                "Admin: Review Requests\n"
                "Pending requests panel is not connected yet."
            )

        # Admin: manage courses
        elif data == MenuBuilder.MANAGE_COURSES:
            await query.edit_message_text(
                "Admin: Manage Courses\n"
                "Course management is not connected yet."
            )

        # Broadcast
        elif data == MenuBuilder.BROADCAST:
            markup = self.menu_builder.get_broadcast_menu()
            await query.edit_message_text(
                "Global Broadcast:",
                reply_markup=markup
            )

        # Unknown action
        else:
            await query.edit_message_text(
                f"Unknown button action: {data}\n"
                "Please return to the main menu using /start."
            )

    async def handle_text_message(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE
    ):
        """Handle text messages during account linking."""

        step = context.user_data.get("auth_step")

        if not step:
            return

        message = update.message
        if message is None or not message.text:
            return

        # Step 1: Receive institutional Student ID.
        if step == "student_id":
            student_id = message.text.strip().upper()

            if self.auth_service is None:
                context.user_data.pop("auth_step", None)
                await message.reply_text(
                    "Authentication service is unavailable."
                )
                return

            result = self.auth_service.request_verification_code(
                student_id
            )

            if result is None:
                await message.reply_text(
                    "Unable to request a verification code.\n\n"
                    "Check that your Student ID exists, your account "
                    "is not already linked, and your student record "
                    "has a registered email address."
                )
                return

            email, code = result

            # Do not expose the verification code in Telegram.
            # Email delivery must be connected before account linking
            # can be completed by a real student.
            context.user_data["pending_student_id"] = student_id
            context.user_data["auth_step"] = "waiting_for_email_delivery"

            await message.reply_text(
                f"A verification code has been generated for "
                f"the registered email address: {email}\n\n"
                "However, email delivery is not connected yet. "
                "Please contact the administrator to complete "
                "account verification."
            )

            # Keep the generated code out of Telegram messages.
            # The email/notification service must deliver it securely.
            return

        elif step == "waiting_for_email_delivery":
            await message.reply_text(
                "Email verification delivery is not configured yet. "
                "Please wait for the administrator to enable it."
            )
