from datetime import datetime
from typing import Optional

class Announcement:
    def __init__(
        self, 
        announcement_id: str, 
        title: str, 
        content: str, 
        author: str, 
        target_section: Optional[str] = None, 
        timestamp: Optional[datetime] = None
    ):
        """
        Represents an institutional broadcast or notice sent by an admin.
        
        :param announcement_id: Unique identifier for the announcement.
        :param title: Headline of the announcement.
        :param content: Full body text of the message.
        :param author: Name or ID of the admin who posted it.
        :param target_section: Optional section filter (e.g., 'AI-Year2'); None means campus-wide.
        :param timestamp: When the announcement was created. Defaults to current time.
        """
        self.announcement_id = announcement_id
        self.title = title
        self.content = content
        self.author = author
        self.target_section = target_section
        self.timestamp = timestamp or datetime.now()

    def format_broadcast(self) -> str:
        """Formats the announcement into a clean markdown message for Telegram output."""
        section_tag = f"[{self.target_section}]" if self.target_section else "[Campus-Wide]"
        formatted_time = self.timestamp.strftime('%Y-%m-%d %H:%M')
        
        return (
            f"📢 **{self.title}** {section_tag}\n\n"
            f"{self.content}\n\n"
            f"👤 *By: {self.author}* | 🕒 *{formatted_time}*"
        )

    def __repr__(self):
        return f"Announcement(id='{self.announcement_id}', title='{self.title}', section='{self.target_section}')"