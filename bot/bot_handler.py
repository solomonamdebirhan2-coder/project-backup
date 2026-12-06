import logging
from telegram import Update
from telegram.ext import ContextTypes
from bot.menus import MenuBuilder
from datetime import datetime
from models.registration import Registration
from models.request import request_from_record
from telegram.error import BadRequest

logger = logging.getLogger(__name__)

class BotHandler:
    def __init__(self):
        self.menu_builder = MenuBuilder()

    async def safe_edit_message(self, query, text, reply_markup=None, parse_mode=None):
        from telegram.error import BadRequest
        try:
            await query.edit_message_text(
                text=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )
        except BadRequest as e:
            if "Message is not modified" in str(e):
                return
            # If Markdown entity parsing fails, fall back to plain text
            if parse_mode:
                await query.edit_message_text(
                    text=text,
                    reply_markup=reply_markup,
                    parse_mode=None
                )
            else:
                raise

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handles the /start command, checking if the user is linked in the database."""
        telegram_id = update.effective_user.id
        db = context.bot_data.get("db")
        
        admin = db.get_admin(telegram_id) if db else None
        student = db.get_student_by_telegram(telegram_id) if db else None
        
        if admin:
            markup = self.menu_builder.get_main_menu("admin")
            await update.message.reply_text(
                f"Welcome back, Administrator {admin.full_name}!\n"
                f"Assigned Sections: {', '.join(admin.sections)}\n\n"
                f"Please select an option below:",
                reply_markup=markup
            )
            return

        if student:
            markup = self.menu_builder.get_main_menu("student")
            await update.message.reply_text(
                f"Welcome back, {student.full_name}!\n"
                f"ID: {student.student_id} | Dept: {student.department} | Sec: {student.section}\n\n"
                f"Please select an option below:",
                reply_markup=markup
            )
            return

        await update.message.reply_text(
            "Welcome to the University Registrar Bot! 🎓\n\n"
            "Your Telegram account is not linked to a student record.\n"
            "Please enter your **Student ID** (e.g., TEST/001) to begin:"
        )
        context.user_data["awaiting_student_id"] = True

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handles incoming text input for verification, linking, request reasons, and admin notes."""
        text = update.message.text.strip()
        telegram_id = update.effective_user.id
        db = context.bot_data.get("db")

        # 1. PRIORITY CHECK: Capturing Admin Rejection Note
        if context.user_data.get("awaiting_admin_rejection_note"):
            request_id = context.user_data.get("pending_admin_action_request_id")
            admin = db.get_admin(telegram_id) if db else None

            if not admin:
                await update.message.reply_text("⚠️ Unauthorized admin action.")
                context.user_data.pop("awaiting_admin_rejection_note", None)
                context.user_data.pop("pending_admin_action_request_id", None)
                return

            req = db.get_request(request_id) if db else None
            if not req:
                await update.message.reply_text("❌ Request not found.")
                context.user_data.pop("awaiting_admin_rejection_note", None)
                context.user_data.pop("pending_admin_action_request_id", None)
                return

            result = req.reject(admin.admin_id, text)
            if result.success:
                db.save_request(req)
                await update.message.reply_text(
                    f"❌ **Request `{request_id}` Rejected.**\nReason: {text}",
                    reply_markup=self.menu_builder.get_main_menu("admin"),
                    parse_mode="Markdown"
                )
            else:
                await update.message.reply_text(f"❌ Failed to reject: {result.message}")

            context.user_data.pop("awaiting_admin_rejection_note", None)
            context.user_data.pop("pending_admin_action_request_id", None)
            return

        # 2. PRIORITY CHECK: Capturing Admin Info Request Note
        if context.user_data.get("awaiting_admin_info_note"):
            request_id = context.user_data.get("pending_admin_action_request_id")
            admin = db.get_admin(telegram_id) if db else None

            if not admin:
                await update.message.reply_text("⚠️ Unauthorized admin action.")
                context.user_data.pop("awaiting_admin_info_note", None)
                context.user_data.pop("pending_admin_action_request_id", None)
                return

            req = db.get_request(request_id) if db else None
            if not req:
                await update.message.reply_text("❌ Request not found.")
                context.user_data.pop("awaiting_admin_info_note", None)
                context.user_data.pop("pending_admin_action_request_id", None)
                return

            result = req.request_information(admin.admin_id, text)
            if result.success:
                db.save_request(req)
                await update.message.reply_text(
                    f"❓ **Information Requested for `{request_id}`.**\nQuery: {text}",
                    reply_markup=self.menu_builder.get_main_menu("admin"),
                    parse_mode="Markdown"
                )
            else:
                await update.message.reply_text(f"❌ Failed to request info: {result.message}")

            context.user_data.pop("awaiting_admin_info_note", None)
            context.user_data.pop("pending_admin_action_request_id", None)
            return
        # 3. PRIORITY CHECK: Capturing Student Petition Justification Reason
        if context.user_data.get("awaiting_request_reason"):
            reason_text = text
            request_type = context.user_data.get("pending_request_type", "withdrawal")
            
            # Immediately clear states to prevent looping or locking
            context.user_data.pop("awaiting_request_reason", None)
            context.user_data.pop("pending_request_type", None)

            student = db.get_student_by_telegram(telegram_id) if db else None

            if not student:
                await update.message.reply_text("⚠️ Unlinked account. Action cancelled.")
                return

            import uuid
            request_id = f"REQ-{uuid.uuid4().hex[:6].upper()}"
            now_iso = datetime.now().isoformat()
            
            try:
                new_request = request_from_record({
                    "request_id": request_id,
                    "request_type": request_type,
                    "student_id": student.student_id,
                    "section": student.section,
                    "reason": reason_text,
                    "category": "PETITION" if request_type == "withdrawal" else "General",
                    "status": "PENDING",
                    "created_at": now_iso,
                    "updated_at": now_iso,
                    "history": [{"status": "PENDING", "timestamp": now_iso}]
                })

                db.save_request(new_request)

                markup = self.menu_builder.get_requests_menu()
                display_type = request_type.replace("_", " ").title()
                await update.message.reply_text(
                    f"✅ **Request Submitted Successfully!**\n\n"
                    f"• **Request ID:** `{request_id}`\n"
                    f"• **Type:** {display_type}\n"
                    f"• **Status:** `PENDING`\n\n"
                    "Your department head will review this submission.",
                    reply_markup=markup,
                    parse_mode="Markdown"
                )
            except Exception as e:
                logger.error(f"Error saving request for student {student.student_id}: {e}", exc_info=True)
                await update.message.reply_text(
                    f"❌ Failed to submit your request due to an internal error: `{str(e)}`",
                    reply_markup=self.menu_builder.get_requests_menu(),
                    parse_mode="Markdown"
                )
            return
        

        # 4. Authentication & Linking Checks
        auth_service = context.bot_data.get("auth_service")
        if not auth_service:
            await update.message.reply_text("⚠️ Authentication service is currently unavailable.")
            return

        if context.user_data.get("awaiting_student_id"):
            result = auth_service.request_verification_code(text)
            
            if result is None:
                await update.message.reply_text(f"❌ {auth_service.last_status}\nPlease try entering a valid Student ID again:")
                return

            email, code = result
            context.user_data["pending_student_id"] = text
            context.user_data["awaiting_student_id"] = False
            context.user_data["awaiting_verification_code"] = True

            await update.message.reply_text(
                f"A verification code has been dispatched to {email}.\n"
                f"(Test Mode Code: `{code}`)\n\n"
                f"Please enter the 6-digit code to complete linking:"
            )
            return

        if context.user_data.get("awaiting_verification_code"):
            student_id = context.user_data.get("pending_student_id")
            success = auth_service.link_account(telegram_id, student_id, text)

            if success:
                context.user_data.pop("pending_student_id", None)
                context.user_data.pop("awaiting_verification_code", None)
                
                markup = self.menu_builder.get_main_menu("student")
                await update.message.reply_text(
                    "✅ **Account successfully linked!**\n"
                    "You now have access to registrar services.",
                    reply_markup=markup
                )
            else:
                await update.message.reply_text(
                    f"❌ Verification failed: {auth_service.last_status}\n"
                    f"Please enter the correct 6-digit code or type /start to restart:"
                )
            return
        # PRIORITY CHECK: Capturing Admin Broadcast Content
        if context.user_data.get("awaiting_broadcast_content"):
            content_text = text
            
            # Immediately clear the state to prevent locking
            context.user_data.pop("awaiting_broadcast_content", None)

            admin = db.get_admin(telegram_id) if db else None

            if not admin:
                await update.message.reply_text("⚠️ Unauthorized admin action.")
                return

            import uuid
            from models.announcement import Announcement

            announcement_id = f"ANN-{uuid.uuid4().hex[:6].upper()}"
            
            try:
                new_announcement = Announcement(
                    announcement_id=announcement_id,
                    title="Official Announcement",
                    content=content_text,
                    author=admin.full_name,
                    target_section=None, # Broadcasts to all sections
                    timestamp=datetime.now()
                )

                # Save to database
                db.save_announcement(new_announcement)

                # Send success confirmation to the admin
                await update.message.reply_text(
                    f"✅ **Broadcast Published Successfully!**\n\n"
                    f"• **ID:** `{announcement_id}`\n"
                    f"• **Author:** {admin.full_name}\n"
                    f"• **Target:** All Sections\n\n"
                    f"_{content_text}_",
                    parse_mode="Markdown"
                )
            except Exception as e:
                logger.error(f"Error publishing broadcast: {e}", exc_info=True)
                await update.message.reply_text(
                    f"❌ Failed to publish broadcast due to an internal error: `{str(e)}`",
                    parse_mode="Markdown"
                )
            return
    async def handle_callback_query(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handles inline menu navigation and dynamic database queries."""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        telegram_id = update.effective_user.id
        db = context.bot_data.get("db")

        student = db.get_student_by_telegram(telegram_id) if db else None
        admin = db.get_admin(telegram_id) if db else None

        # 1. Student Profile
        if data == MenuBuilder.PROFILE:
            if student:
                text = (
                    "👤 **Student Profile**\n\n"
                    f"• **Name:** {student.full_name}\n"
                    f"• **ID:** {student.student_id}\n"
                    f"• **Department:** {student.department}\n"
                    f"• **Section:** {student.section}\n"
                    f"• **Academic Level:** Year {student.year}, Semester {student.semester}\n"
                    f"• **Email:** {student.email}\n"
                    f"• **Account Status:** {student.status}"
                )
            else:
                text = "⚠️ Student profile not found. Please type /start to authenticate."
            await self.safe_edit_message(query, text, parse_mode="Markdown", reply_markup=MenuBuilder.get_back_to_main_menu())

        # 2. Course Registration Hub Menu
        elif data == MenuBuilder.REGISTRATION:
            await self.safe_edit_message(
                query,
                "📝 **Course Registration Submenu**\n\nSelect an option below to register for term courses or make adjustments:",
                reply_markup=MenuBuilder.get_registration_menu(),
                parse_mode="Markdown"
            )

        # 3. Semester Course Registration
        elif data == MenuBuilder.COURSE_REGISTRATION:
            if not student:
                await self.safe_edit_message(query, "⚠️ Unlinked account.")
                return

            all_courses = db.get_courses() if db else []
            
            # Safely resolve course status (handling both string attributes and methods)
            available_courses = []
            for c in all_courses:
                s = getattr(c, 'status', 'OPEN')
                resolved_status = s() if callable(s) else str(s)
                if resolved_status == 'OPEN':
                    available_courses.append(c)

            if available_courses:
                markup = self.menu_builder.get_course_enrollment_menu(available_courses)
                text = "📚 **Semester Course Registration**\n\nSelect courses for your term schedule:"
            else:
                markup = self.menu_builder.get_registration_menu()
                text = "ℹ️ No open courses found for registration at this time."

            await self.safe_edit_message(query, text, reply_markup=markup, parse_mode="Markdown")
        # 4. Add/Drop Course Hub
        elif data == MenuBuilder.ADD_DROP_COURSE:
            if not student:
                await self.safe_edit_message(query, "⚠️ Unlinked account.")
                return

            markup = MenuBuilder.get_add_drop_menu()
            await self.safe_edit_message(
                query,
                "📝 **Add/Drop Adjustment Window**\n\nModify your active schedule below:",
                reply_markup=markup,
                parse_mode="Markdown"
            )

        # 5. Registration Slip View
        elif data == MenuBuilder.REGISTRATION_SLIP:
            if student:
                registrations = db.get_registrations(student.student_id)
                if registrations:
                    course_list = "\n".join([f"• `{r.course_code}` - Section {r.section} ({r.status})" for r in registrations])
                    text = f"📄 **Registration Slip ({student.student_id})**\n\n{course_list}"
                else:
                    text = "📄 **Registration Slip**\n\nNo active course registrations found for this semester."
            else:
                text = "⚠️ Unlinked account."
            await self.safe_edit_message(query, text, reply_markup=MenuBuilder.get_registration_menu(), parse_mode="Markdown")

       # 6. Academic Info Hub Menu
        elif data == MenuBuilder.ACADEMIC_INFO:
            if student:
                text = (
                    f"📊 **Academic Info Summary**\n\n"
                    f"• **Student Name:** {student.full_name}\n"
                    f"• **Department:** {student.department}\n"
                    f"• **Current Period:** Year {student.year}, Semester {student.semester}\n"
                    f"• **Status:** {student.status}"
                )
            else:
                text = "📊 **Academic Info**\nPlease select an option below:"
            await self.safe_edit_message(query, text, reply_markup=MenuBuilder.get_academic_info_menu(), parse_mode="Markdown")

       # 6a. Academic Info Submenus (Catching any variation of grades, schedule, transcript, curriculum)
        elif any(keyword in data.lower() for keyword in ["grade", "schedule", "transcript", "curriculum", "checklist"]):
            if not student:
                await self.safe_edit_message(query, "⚠️ Unlinked account.")
                return

            data_lower = data.lower()

            if "grade" in data_lower:
                registrations = db.get_registrations(student.student_id) if db else []
                active_regs = [r for r in registrations if r.status in ("ACTIVE", "REGISTERED")]
                
                if not active_regs:
                    text = f"📊 **Grade Report — Year {student.year}, Sem {student.semester}**\n\nNo active course registrations found for the current term."
                else:
                    lines = [f"📊 **Grade Report — Year {student.year}, Sem {student.semester}**\n"]
                    for reg in active_regs:
                        lines.append(f"• **{reg.course_code}** (Sec {reg.section}): `In Progress`")
                    text = "\n".join(lines)

            elif "schedule" in data_lower:
                registrations = db.get_registrations(student.student_id) if db else []
                active_regs = [r for r in registrations if r.status in ("ACTIVE", "REGISTERED")]
                
                if not active_regs:
                    text = f"🗓️ **Class Schedule — Year {student.year}, Sem {student.semester}**\n\nNo active courses enrolled to generate a schedule."
                else:
                    lines = [f"🗓️ **Weekly Class Schedule**\n"]
                    for reg in active_regs:
                        course = db.get_course(reg.course_code, reg.section) if db else None
                        sched = course.schedule if course and course.schedule else "TBA"
                        instructor = course.instructor if course and course.instructor else "TBA"
                        lines.append(f"• **{reg.course_code}**: {sched} (Instructor: {instructor})")
                    text = "\n".join(lines)

            elif "curriculum" in data_lower or "checklist" in data_lower:
                text = (
                    f"📚 **Curriculum & Checklist**\n\n"
                    f"• **Program:** {student.department}\n"
                    f"• **Batch Year:** Year {student.year}, Semester {student.semester}\n"
                    f"• **Status:** Tracking core major requirements & electives.\n\n"
                    f"All prerequisite tracks for Artificial Intelligence Technology are active."
                )

            else:  # Transcript or default academic info
                text = (
                    f"📄 **Unofficial Transcript Preview**\n\n"
                    f"• **Student ID:** `{student.student_id}`\n"
                    f"• **Department:** {student.department}\n"
                    f"• **Standing:** Regular Student\n"
                    f"• **Cumulative GPA:** `4.00`"
                )

            await self.safe_edit_message(query, text, reply_markup=MenuBuilder.get_academic_info_menu(), parse_mode="Markdown")
        # 7. Student Requests Hub Menu
        elif data == MenuBuilder.REQUESTS:
            await self.safe_edit_message(
                query,
                "📥 **Student Requests Hub**\n\nSelect an option below to submit a petition or view history:",
                reply_markup=MenuBuilder.get_requests_menu(),
                parse_mode="Markdown"
            )

        # 8. Student Petition Request Triggers
        elif data in (
            MenuBuilder.WITHDRAWAL_REQUEST,
            MenuBuilder.RE_EXAM_REQUEST,
            MenuBuilder.MAKEUP_REQUEST,
            MenuBuilder.COMPLAINT_REQUEST
        ):
            if not student:
                await self.safe_edit_message(query, "⚠️ Unlinked account.")
                return

            request_type_map = {
                MenuBuilder.WITHDRAWAL_REQUEST: "withdrawal",
                MenuBuilder.RE_EXAM_REQUEST: "re_exam",
                MenuBuilder.MAKEUP_REQUEST: "makeup",
                MenuBuilder.COMPLAINT_REQUEST: "complaint"
            }
            
            selected_type = request_type_map.get(data, "withdrawal")
            context.user_data["awaiting_request_reason"] = True
            context.user_data["pending_request_type"] = selected_type

            display_name = selected_type.replace("_", " ").title()
            await self.safe_edit_message(
                query,
                f"📝 **Submitting: {display_name}**\n\n"
                "Please type a brief justification or reason for this request in the chat below:",
                parse_mode="Markdown"
            )

        # Inside your MY_REQUESTS handler (around line 418)
        elif data == MenuBuilder.MY_REQUESTS:
            if not student:
                await self.safe_edit_message(query, "⚠️ Unlinked account.")
                return

            requests = db.get_requests_by_student(student.student_id) if db else []

            if not requests:
                text = "📭 You have not submitted any requests yet."
            else:
                lines = ["📋 **My Submitted Requests**\n"]
                for req in requests:
                    clean_type = str(req.request_type).replace("_", " ").title()
                    # Strip Markdown-breaking characters from user text
                    safe_reason = str(req.reason).replace("*", "").replace("_", " ").replace("`", "")
                    lines.append(
                        f"• **ID:** `{req.request_id}` | **Type:** {clean_type}\n"
                        f"  **Status:** `{req.status}`\n"
                        f"  **Reason:** {safe_reason}\n"
                    )
                text = "\n".join(lines)

            await self.safe_edit_message(
                query,
                text,
                reply_markup=MenuBuilder.get_requests_menu(),
                parse_mode="Markdown"
            )

        # 10. Campus Info
        elif data == MenuBuilder.CAMPUS_INFO:
            announcements = db.get_announcements() if db else []
            if announcements:
                latest = announcements[0]
                text = (
                    f"ℹ️ **Campus Info & Announcements**\n\n"
                    f"📌 **{latest.title}**\n"
                    f"{latest.content}\n"
                    f"_*Posted by {latest.author} on {latest.timestamp.strftime('%Y-%m-%d')}*_"
                )
            else:
                text = "ℹ️ **Campus Info**\nLibrary hours: Mon–Fri 8:00 AM – 10:00 PM.\nNo recent announcements."
            await self.safe_edit_message(query, text, parse_mode="Markdown", reply_markup=MenuBuilder.get_back_to_main_menu())

        # 11. Admin Panel: Review Pending Requests (Interactive Button List)
        elif data == MenuBuilder.REVIEW_REQUESTS:
            if admin:
                pending_requests = db.get_requests_for_sections(admin.sections) if db else []
                if pending_requests:
                    markup = self.menu_builder.get_admin_requests_menu(pending_requests)
                    text = "📋 **Admin: Pending Section Requests**\n\nSelect a request below to inspect and take action:"
                else:
                    markup = MenuBuilder.get_back_to_main_menu()
                    text = "📋 **Admin: Review Requests**\nNo pending requests for your assigned sections."
            else:
                markup = MenuBuilder.get_back_to_main_menu()
                text = "⚠️ Access denied. You are not registered as an administrator."
            await self.safe_edit_message(query, text, parse_mode="Markdown", reply_markup=markup)

        # 12. Admin Panel: Inspect Specific Request
        elif data.startswith(MenuBuilder.ADMIN_INSPECT_PREFIX):
            if not admin:
                await self.safe_edit_message(query, "⚠️ Access denied.")
                return

            request_id = data.split(":")[-1]
            req = db.get_request(request_id) if db else None

            if not req:
                await self.safe_edit_message(query, "❌ Request not found.", reply_markup=MenuBuilder.get_back_to_main_menu())
                return

            # Optional: start review automatically if PENDING
            if req.status == req.PENDING:
                req.start_review(admin.admin_id)
                db.save_request(req)

            details_text = req.details()
            markup = self.menu_builder.get_admin_request_detail_menu(request_id)
            await self.safe_edit_message(query, f"🔍 **Request Inspection**\n\n```text\n{details_text}\n```", parse_mode="Markdown", reply_markup=markup)

        # 13. Admin Action: Approve Request
        elif data.startswith(MenuBuilder.ADMIN_APPROVE_PREFIX):
            if not admin:
                await self.safe_edit_message(query, "⚠️ Access denied.")
                return

            request_id = data.split(":")[-1]
            req = db.get_request(request_id) if db else None

            if not req:
                await self.safe_edit_message(query, "❌ Request not found.")
                return

            result = req.approve(admin.admin_id, note="Approved by admin.")
            if result.success:
                db.save_request(req)
                await self.safe_edit_message(
                    query,
                    f"✅ **Request `{request_id}` Approved Successfully!**",
                    reply_markup=MenuBuilder.get_admin_request_detail_menu(request_id),
                    parse_mode="Markdown"
                )
            else:
                await self.safe_edit_message(
                    query,
                    f"❌ Failed to approve: {result.message}",
                    reply_markup=MenuBuilder.get_admin_request_detail_menu(request_id)
                )

        # 14. Admin Action: Reject Prompt
        elif data.startswith(MenuBuilder.ADMIN_REJECT_PREFIX):
            if not admin:
                await self.safe_edit_message(query, "⚠️ Access denied.")
                return

            request_id = data.split(":")[-1]
            context.user_data["awaiting_admin_rejection_note"] = True
            context.user_data["pending_admin_action_request_id"] = request_id

            await self.safe_edit_message(
                query,
                f"❌ **Rejecting Request `{request_id}`**\n\n"
                "Please type the reason for rejection in the chat below:",
                parse_mode="Markdown"
            )

        # 15. Admin Action: Request Info Prompt
        elif data.startswith(MenuBuilder.ADMIN_INFO_PREFIX):
            if not admin:
                await self.safe_edit_message(query, "⚠️ Access denied.")
                return

            request_id = data.split(":")[-1]
            context.user_data["awaiting_admin_info_note"] = True
            context.user_data["pending_admin_action_request_id"] = request_id

            await self.safe_edit_message(
                query,
                f"❓ **Requesting More Info for `{request_id}`**\n\n"
                "Please type what information you need from the student in the chat below:",
                parse_mode="Markdown"
            )

        # 16. Admin Panel: Manage Courses Hub
        elif data == MenuBuilder.MANAGE_COURSES:
            if admin:
                courses = db.get_courses() if db else []
                if courses:
                    markup = self.menu_builder.get_admin_courses_menu(courses)
                    text = "📚 **Department Course Management**\n\nSelect a course below to inspect or change its status/capacity:"
                else:
                    markup = MenuBuilder.get_back_to_main_menu()
                    text = "📚 **Manage Courses**\nNo courses found in the database."
            else:
                markup = MenuBuilder.get_back_to_main_menu()
                text = "⚠️ Access denied. You are not registered as an administrator."
            await self.safe_edit_message(query, text, parse_mode="Markdown", reply_markup=markup)

       # 16a. Admin Course Inspection Detail
        elif data.startswith(MenuBuilder.ADMIN_COURSE_INSPECT_PREFIX):
            if not admin:
                await self.safe_edit_message(query, "⚠️ Access denied.")
                return

            course_code = data.split(":")[-1]
            courses = db.get_courses() if db else []
            course = next((c for c in courses if c.code == course_code), None)

            if not course:
                await self.safe_edit_message(query, "❌ Course not found.", reply_markup=MenuBuilder.get_back_to_main_menu())
                return

            text = (
                f"📖 **Course Detail: {course.title}** (`{course.code}`)\n\n"
                f"• **Instructor:** {getattr(course, 'instructor', 'TBA')}\n"
                f"• **Schedule:** {getattr(course, 'schedule', 'TBA')}\n"
                f"• **Credits:** {getattr(course, 'credits', 3)}\n"
                f"• **Section:** {getattr(course, 'section', 'A')}\n"
                f"• **Capacity:** {getattr(course, 'enrolled', 0)} / {getattr(course, 'capacity', 30)} enrolled\n"
                f"• **Status:** `{getattr(course, 'status', 'OPEN')}`"
            )
            markup = self.menu_builder.get_admin_course_detail_menu(course.code, getattr(course, 'status', 'OPEN'))
            await self.safe_edit_message(query, text, parse_mode="Markdown", reply_markup=markup)

        # 16b. Admin Action: Toggle Course Open/Closed Status
        elif data.startswith(MenuBuilder.ADMIN_COURSE_TOGGLE_PREFIX):
            if not admin:
                await self.safe_edit_message(query, "⚠️ Access denied.")
                return

            course_code = data.split(":")[-1]
            courses = db.get_courses() if db else []
            course = next((c for c in courses if c.code == course_code), None)

            if course:
                current_status = getattr(course, 'status', 'OPEN')
                new_status = "CLOSED" if current_status == "OPEN" else "OPEN"
                course.status = new_status
                db.save_course(course)
                
                text = (
                    f"✅ **Updated `{course.code}` Status to `{new_status}`!**\n\n"
                    f"• **Course:** {course.title}\n"
                    f"• **Enrolled:** {getattr(course, 'enrolled', 0)} / {getattr(course, 'capacity', 30)}"
                )
                markup = self.menu_builder.get_admin_course_detail_menu(course.code, new_status)
                await self.safe_edit_message(query, text, parse_mode="Markdown", reply_markup=markup)

        # 16c. Admin Action: Increase Capacity by 5 Seats
        elif data.startswith(MenuBuilder.ADMIN_COURSE_CAPACITY_PREFIX):
            if not admin:
                await self.safe_edit_message(query, "⚠️ Access denied.")
                return

            course_code = data.split(":")[-1]
            courses = db.get_courses() if db else []
            course = next((c for c in courses if c.code == course_code), None)

            if course:
                course.capacity = getattr(course, 'capacity', 30) + 5
                db.save_course(course)
                
                text = (
                    f"✅ **Expanded `{course.code}` Capacity!**\n\n"
                    f"• **Course:** {course.title}\n"
                    f"• **New Capacity:** {getattr(course, 'enrolled', 0)} / {course.capacity} seats"
                )
                markup = self.menu_builder.get_admin_course_detail_menu(course.code, getattr(course, 'status', 'OPEN'))
                await self.safe_edit_message(query, text, parse_mode="Markdown", reply_markup=markup)

        # Admin Panel: Global Broadcast Menu Hub
        elif data == MenuBuilder.BROADCAST:
            if not admin:
                await self.safe_edit_message(query, "⚠️ Access denied.")
                return
            await self.safe_edit_message(
                query,
                "📢 **Global Broadcast Panel**\n\nSelect an option below:",
                reply_markup=MenuBuilder.get_broadcast_menu(),
                parse_mode="Markdown"
            )

        # Admin Action: Trigger Broadcast Input Prompt
        elif data == MenuBuilder.BROADCAST_TRIGGER:
            if not admin:
                await self.safe_edit_message(query, "⚠️ Access denied.")
                return
            
            context.user_data["awaiting_broadcast_content"] = True
            await self.safe_edit_message(
                query,
                "📢 **New Announcement**\n\n"
                "Please type the announcement content you want to broadcast to all students in the chat below:",
                parse_mode="Markdown"
            )

        # 18. Re-trigger Auth Link
        elif data == MenuBuilder.AUTH_LINK:
            await self.safe_edit_message(query, "🔗 **Account Linking**\nPlease provide your Student ID via /start.")

        # 19. Navigation: Main Menu / Back
        elif data == MenuBuilder.MAIN_MENU or data == MenuBuilder.BACK:
            role = "admin" if admin else "student"
            markup = self.menu_builder.get_main_menu(role)
            await self.safe_edit_message(
                query,
                "Welcome back! Please select an option below:",
                reply_markup=markup
            )

       # 20. Course Enrollment Action Menu
        elif data == MenuBuilder.COURSE_ENROLL_MENU:
            if not student:
                await self.safe_edit_message(query, "⚠️ Unlinked account.")
                return

            all_courses = db.get_courses() if db else []
            
            # Safely resolve course status
            available_courses = []
            for c in all_courses:
                s = getattr(c, 'status', 'OPEN')
                resolved_status = s() if callable(s) else str(s)
                if resolved_status == 'OPEN':
                    available_courses.append(c)

            if available_courses:
                markup = self.menu_builder.get_course_enrollment_menu(available_courses)
                text = "📚 **Available Courses for Enrollment**\n\nTap a course below to enroll instantly:"
            else:
                markup = self.menu_builder.get_registration_menu()
                text = "ℹ️ No open courses found for your section/year at this time."

            await self.safe_edit_message(query, text, reply_markup=markup, parse_mode="Markdown")

        # 21. Process Individual Course Enrollment Action
        elif data.startswith("course:enroll:"):
            if not student:
                await self.safe_edit_message(query, "⚠️ Unlinked account.")
                return

            course_code = data.split(":")[-1]
            course = db.get_course(course_code, student.section)
            
            if not course:
                await self.safe_edit_message(
                    query,
                    "❌ Course not found or unavailable for your section.",
                    reply_markup=MenuBuilder.get_registration_menu()
                )
                return

            existing_regs = db.get_registrations(student.student_id)
            already_enrolled = any(r.course_code == course_code and r.status in ("ACTIVE", "REGISTERED") for r in existing_regs)

            if already_enrolled:
                await self.safe_edit_message(
                    query,
                    f"⚠️ You are already enrolled in **{course.title}** (`{course.code}`).",
                    reply_markup=MenuBuilder.get_registration_menu(),
                    parse_mode="Markdown"
                )
                return
            new_reg = Registration(
                student_id=student.student_id,
                course_code=course.code,
                section=student.section,
                year=student.year,
                semester=student.semester,
                academic_period=f"Year {student.year} Sem {student.semester}",
                registration_type="CURRENT"  # Changed from "REGULAR" to "CURRENT"
            )

            try:
                db.save_registration(new_reg)
                await self.safe_edit_message(
                    query,
                    f"✅ **Successfully Enrolled!**\n\n"
                    f"**Course:** {course.title} (`{course.code}`)\n"
                    f"**Credits:** {course.credits}\n"
                    f"**Instructor:** {course.instructor}",
                    reply_markup=MenuBuilder.get_registration_menu(),
                    parse_mode="Markdown"
                )
            except Exception as e:
                logger.error(f"Enrollment error: {e}")
                await self.safe_edit_message(
                    query,
                    "❌ Failed to process course registration due to a database error.",
                    reply_markup=MenuBuilder.get_registration_menu()
                )

        # 22. Course Drop Hub Menu
        elif data == MenuBuilder.COURSE_DROP_MENU:
            if not student:
                await self.safe_edit_message(query, "⚠️ Unlinked account.")
                return

            registrations = db.get_registrations(student.student_id) if db else []
            active_regs = [r for r in registrations if r.status in ("ACTIVE", "REGISTERED")]
            
            if active_regs:
                markup = self.menu_builder.get_course_drop_menu(active_regs)
                text = "❌ **Drop a Course**\n\nSelect a course below to drop it from your schedule:"
            else:
                markup = MenuBuilder.get_registration_menu()
                text = "ℹ️ You have no active course registrations available to drop."

            await self.safe_edit_message(query, text, parse_mode="Markdown", reply_markup=markup)

        # 23. Process Individual Course Drop Action
        elif data.startswith("course:drop:"):
            if not student:
                await self.safe_edit_message(query, "⚠️ Unlinked account.")
                return

            course_code = data.split(":")[-1]
            success = db.drop_student_course(student.student_id, course_code) if db else False

            if success:
                await self.safe_edit_message(
                    query,
                    f"✅ **Course Dropped Successfully**\n\n"
                    f"Course code `{course_code}` has been removed from your active schedule.",
                    reply_markup=MenuBuilder.get_registration_menu(),
                    parse_mode="Markdown"
                )
            else:
                await self.safe_edit_message(
                    query,
                    f"❌ Failed to drop course `{course_code}`. It may already be dropped or inactive.",
                    reply_markup=MenuBuilder.get_registration_menu(),
                    parse_mode="Markdown"
                )

        else:
            await self.safe_edit_message(query, "⚠️ Unrecognized action. Please type /start to reload.")