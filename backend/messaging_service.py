"""
Messaging Service for TraceFound
Handles direct messaging, item discussions, and real-time notifications
"""

import json
from datetime import datetime, timezone
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class MessagingService:
    """Service for managing all messaging operations"""
    
    def __init__(self, db):
        """Initialize with database wrapper"""
        self.db = db
        self.active_sessions = {}  # Track active user sessions for real-time updates
    
    def send_message(self, sender_id: int, recipient_id: int, content: str) -> Dict:
        """Send a direct message"""
        try:
            # Check if users are blocked
            if self.db.is_blocked(recipient_id, sender_id):
                return {
                    'success': False,
                    'error': 'User has blocked you',
                    'blocked': True
                }
            
            # Check for empty message
            if not content or not content.strip():
                return {
                    'success': False,
                    'error': 'Message cannot be empty'
                }
            
            # Check message length
            if len(content) > 5000:
                return {
                    'success': False,
                    'error': 'Message is too long (max 5000 characters)'
                }
            
            # Send message
            msg_id = self.db.send_direct_message(sender_id, recipient_id, content.strip())
            
            if msg_id:
                message = self.db.fetchone("""
                    SELECT id, sender_id, recipient_id, content, is_read, created_at
                    FROM direct_messages WHERE id = ?
                """, (msg_id,))
                
                return {
                    'success': True,
                    'message_id': msg_id,
                    'message': dict(message) if message else None
                }
            else:
                return {
                    'success': False,
                    'error': 'Failed to send message'
                }
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return {
                'success': False,
                'error': 'Failed to send message'
            }
    
    def get_conversation(self, user_id: int, other_user_id: int, page: int = 1, per_page: int = 50) -> Dict:
        """Get conversation between two users"""
        try:
            offset = (page - 1) * per_page
            messages = self.db.get_direct_messages(user_id, other_user_id, limit=per_page, offset=offset)
            
            # Mark as read
            self.db.mark_messages_read(user_id, other_user_id)
            
            return {
                'success': True,
                'messages': messages,
                'page': page,
                'per_page': per_page,
                'total': len(messages)
            }
        except Exception as e:
            logger.error(f"Error getting conversation: {e}")
            return {
                'success': False,
                'error': 'Failed to get conversation'
            }
    
    def get_inbox(self, user_id: int) -> Dict:
        """Get user's message inbox"""
        try:
            conversations = self.db.get_conversations(user_id)
            
            result = []
            for conv in conversations:
                other_user_id = conv['other_user_id']
                unread_count = self.db.fetchone("""
                    SELECT COUNT(*) as count FROM direct_messages
                    WHERE (sender_id = ? AND recipient_id = ? AND is_read = 0)
                       OR (sender_id = ? AND recipient_id = ? AND is_read = 0)
                """, (user_id, other_user_id, other_user_id, user_id))
                
                result.append({
                    'conversation_id': conv['id'],
                    'other_user_id': other_user_id,
                    'other_user_name': conv['name'],
                    'last_message': conv['last_message_preview'],
                    'unread_count': unread_count['count'] if unread_count else 0,
                    'updated_at': conv['updated_at']
                })
            
            return {
                'success': True,
                'conversations': result
            }
        except Exception as e:
            logger.error(f"Error getting inbox: {e}")
            return {
                'success': False,
                'error': 'Failed to get inbox'
            }
    
    def block_user(self, blocker_id: int, blocked_id: int, reason: str = None) -> Dict:
        """Block a user"""
        try:
            self.db.block_user(blocker_id, blocked_id, reason)
            return {
                'success': True,
                'message': f'User blocked successfully'
            }
        except Exception as e:
            logger.error(f"Error blocking user: {e}")
            return {
                'success': False,
                'error': 'Failed to block user'
            }
    
    def unblock_user(self, blocker_id: int, blocked_id: int) -> Dict:
        """Unblock a user"""
        try:
            self.db.unblock_user(blocker_id, blocked_id)
            return {
                'success': True,
                'message': 'User unblocked successfully'
            }
        except Exception as e:
            logger.error(f"Error unblocking user: {e}")
            return {
                'success': False,
                'error': 'Failed to unblock user'
            }
    
    def get_blocked_users(self, user_id: int) -> Dict:
        """Get user's blocked users list"""
        try:
            blocked_users = self.db.get_blocked_users(user_id)
            return {
                'success': True,
                'blocked_users': blocked_users
            }
        except Exception as e:
            logger.error(f"Error getting blocked users: {e}")
            return {
                'success': False,
                'error': 'Failed to get blocked users'
            }
    
    # Item Discussion Methods
    def add_discussion_comment(self, item_type: str, item_id: int, user_id: int, content: str) -> Dict:
        """Add a comment to item discussion"""
        try:
            if not content or not content.strip():
                return {'success': False, 'error': 'Comment cannot be empty'}
            
            if len(content) > 1000:
                return {'success': False, 'error': 'Comment is too long (max 1000 characters)'}
            
            discussion_id = self.db.create_discussion(item_type, item_id, user_id, content.strip())
            
            if discussion_id:
                return {
                    'success': True,
                    'discussion_id': discussion_id,
                    'message': 'Comment added successfully'
                }
            else:
                return {'success': False, 'error': 'Failed to add comment'}
        except Exception as e:
            logger.error(f"Error adding discussion comment: {e}")
            return {'success': False, 'error': 'Failed to add comment'}
    
    def add_discussion_reply(self, discussion_id: int, user_id: int, content: str) -> Dict:
        """Add a reply to a discussion comment"""
        try:
            if not content or not content.strip():
                return {'success': False, 'error': 'Reply cannot be empty'}
            
            if len(content) > 500:
                return {'success': False, 'error': 'Reply is too long (max 500 characters)'}
            
            reply_id = self.db.add_discussion_reply(discussion_id, user_id, content.strip())
            
            if reply_id:
                return {
                    'success': True,
                    'reply_id': reply_id,
                    'message': 'Reply added successfully'
                }
            else:
                return {'success': False, 'error': 'Failed to add reply'}
        except Exception as e:
            logger.error(f"Error adding discussion reply: {e}")
            return {'success': False, 'error': 'Failed to add reply'}
    
    def get_item_discussions(self, item_type: str, item_id: int, page: int = 1, per_page: int = 10) -> Dict:
        """Get discussions for an item"""
        try:
            offset = (page - 1) * per_page
            discussions = self.db.get_discussions(item_type, item_id, limit=per_page, offset=offset)
            
            for disc in discussions:
                replies = self.db.get_discussion_replies(disc['id'])
                disc['replies'] = replies
            
            return {
                'success': True,
                'discussions': discussions,
                'page': page,
                'per_page': per_page
            }
        except Exception as e:
            logger.error(f"Error getting item discussions: {e}")
            return {
                'success': False,
                'error': 'Failed to get discussions'
            }
    
    # Moderation Methods
    def report_message(self, message_type: str, message_id: int, reported_by: int, reason: str) -> Dict:
        """Report a message for moderation"""
        try:
            if not reason or not reason.strip():
                return {'success': False, 'error': 'Reason is required'}
            
            self.db.report_message(message_type, message_id, reported_by, reason.strip())
            return {
                'success': True,
                'message': 'Message reported for review'
            }
        except Exception as e:
            logger.error(f"Error reporting message: {e}")
            return {
                'success': False,
                'error': 'Failed to report message'
            }
    
    def get_pending_reports(self, admin_id: int) -> Dict:
        """Get pending moderation reports (admin only)"""
        try:
            # Check admin status
            admin = self.db.get_user_by_id(admin_id)
            if not admin or admin['role'] != 'admin':
                return {'success': False, 'error': 'Unauthorized', 'unauthorized': True}
            
            reports = self.db.get_pending_reports()
            return {
                'success': True,
                'reports': reports
            }
        except Exception as e:
            logger.error(f"Error getting reports: {e}")
            return {
                'success': False,
                'error': 'Failed to get reports'
            }
    
    def moderate_message(self, report_id: int, moderator_id: int, action: str, notes: str = None) -> Dict:
        """Moderate a reported message"""
        try:
            # Check admin status
            admin = self.db.get_user_by_id(moderator_id)
            if not admin or admin['role'] != 'admin':
                return {'success': False, 'error': 'Unauthorized', 'unauthorized': True}
            
            if action not in ['approved', 'rejected', 'deleted']:
                return {'success': False, 'error': 'Invalid action'}
            
            self.db.moderate_message(report_id, moderator_id, action, notes)
            return {
                'success': True,
                'message': f'Message {action} successfully'
            }
        except Exception as e:
            logger.error(f"Error moderating message: {e}")
            return {
                'success': False,
                'error': 'Failed to moderate message'
            }
    
    # Reaction Methods
    def add_reaction(self, message_type: str, message_id: int, user_id: int, emoji: str) -> Dict:
        """Add emoji reaction to a message"""
        try:
            # Validate emoji
            if not emoji or len(emoji) > 2:
                return {'success': False, 'error': 'Invalid emoji'}
            
            self.db.add_reaction(message_type, message_id, user_id, emoji)
            reactions = self.db.get_reactions(message_type, message_id)
            
            return {
                'success': True,
                'reactions': reactions,
                'message': 'Reaction added'
            }
        except Exception as e:
            logger.error(f"Error adding reaction: {e}")
            return {
                'success': False,
                'error': 'Failed to add reaction'
            }
    
    def remove_reaction(self, message_type: str, message_id: int, user_id: int, emoji: str) -> Dict:
        """Remove emoji reaction from a message"""
        try:
            self.db.remove_reaction(message_type, message_id, user_id, emoji)
            reactions = self.db.get_reactions(message_type, message_id)
            
            return {
                'success': True,
                'reactions': reactions,
                'message': 'Reaction removed'
            }
        except Exception as e:
            logger.error(f"Error removing reaction: {e}")
            return {
                'success': False,
                'error': 'Failed to remove reaction'
            }
    
    # Real-time session tracking
    def register_session(self, user_id: int, session_id: str) -> None:
        """Register a user session for real-time updates"""
        if user_id not in self.active_sessions:
            self.active_sessions[user_id] = []
        self.active_sessions[user_id].append(session_id)
    
    def unregister_session(self, user_id: int, session_id: str) -> None:
        """Unregister a user session"""
        if user_id in self.active_sessions:
            self.active_sessions[user_id] = [
                s for s in self.active_sessions[user_id] if s != session_id
            ]
            if not self.active_sessions[user_id]:
                del self.active_sessions[user_id]
    
    def is_user_online(self, user_id: int) -> bool:
        """Check if user is currently online"""
        return user_id in self.active_sessions and len(self.active_sessions[user_id]) > 0
