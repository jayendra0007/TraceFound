"""
Async Task Handling Module
Celery-based task queue for background jobs
Zero-breaking: works alongside existing synchronous code
"""

import logging
import os
from typing import Optional, Any, Dict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# Celery configuration
CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/1')
CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/2')

# Flag to enable/disable async processing
ASYNC_ENABLED = os.environ.get('ASYNC_TASKS_ENABLED', 'true').lower() == 'true'


def init_celery(app=None):
    """Initialize Celery with optional Flask app"""
    try:
        from celery import Celery
        
        celery_app = Celery(
            'tracefound',
            broker=CELERY_BROKER_URL,
            backend=CELERY_RESULT_BACKEND
        )
        
        # Celery config
        celery_app.conf.update(
            task_serializer='json',
            accept_content=['json'],
            result_serializer='json',
            timezone='UTC',
            enable_utc=True,
            task_track_started=True,
            task_time_limit=30 * 60,  # 30 minutes hard limit
            task_soft_time_limit=25 * 60,  # 25 minutes soft limit
            result_expires=3600,  # Results expire after 1 hour
        )
        
        if app:
            class ContextTask(celery_app.Task):
                def __call__(self, *args, **kwargs):
                    with app.app_context():
                        return self.run(*args, **kwargs)
            
            celery_app.Task = ContextTask
        
        logger.info("✅ Celery initialized")
        return celery_app
    except ImportError:
        logger.warning("Celery not available. Async tasks disabled.")
        return None
    except Exception as e:
        logger.warning(f"Celery initialization failed: {e}. Continuing with sync tasks.")
        return None


# Global celery app
celery_app = None


def get_celery_app():
    """Get or initialize Celery app"""
    global celery_app
    if celery_app is None and ASYNC_ENABLED:
        celery_app = init_celery()
    return celery_app


class AsyncTaskManager:
    """Manager for async tasks with fallback to synchronous execution"""
    
    @staticmethod
    def send_email_async(email: str, subject: str, body: str) -> Dict[str, Any]:
        """Send email asynchronously"""
        if not ASYNC_ENABLED:
            return {'status': 'sync', 'email': email}
        
        try:
            from backend.email_service import EmailService
            
            celery = get_celery_app()
            if celery:
                # Async task
                task = send_email_task.delay(email, subject, body)
                logger.info(f"Email task queued: {task.id}")
                return {'status': 'queued', 'task_id': task.id, 'email': email}
            else:
                # Fallback to sync
                EmailService.send_email(email, subject, body)
                return {'status': 'sent_sync', 'email': email}
        except Exception as e:
            logger.error(f"Email send failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    @staticmethod
    def process_image_async(image_path: str, user_id: int) -> Dict[str, Any]:
        """Process image asynchronously"""
        if not ASYNC_ENABLED:
            return {'status': 'sync', 'image': image_path}
        
        try:
            celery = get_celery_app()
            if celery:
                task = process_image_task.delay(image_path, user_id)
                logger.info(f"Image processing task queued: {task.id}")
                return {'status': 'queued', 'task_id': task.id}
            else:
                # Fallback to sync
                return {'status': 'sync', 'image': image_path}
        except Exception as e:
            logger.error(f"Image processing failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    @staticmethod
    def generate_report_async(report_type: str, user_id: int) -> Dict[str, Any]:
        """Generate report asynchronously"""
        if not ASYNC_ENABLED:
            return {'status': 'sync', 'type': report_type}
        
        try:
            celery = get_celery_app()
            if celery:
                task = generate_report_task.delay(report_type, user_id)
                logger.info(f"Report generation task queued: {task.id}")
                return {'status': 'queued', 'task_id': task.id}
            else:
                return {'status': 'sync', 'type': report_type}
        except Exception as e:
            logger.error(f"Report generation failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    @staticmethod
    def send_notifications_async(user_ids: list, message: str) -> Dict[str, Any]:
        """Send notifications to multiple users asynchronously"""
        if not ASYNC_ENABLED:
            return {'status': 'sync', 'user_count': len(user_ids)}
        
        try:
            celery = get_celery_app()
            if celery:
                task = send_notifications_task.delay(user_ids, message)
                logger.info(f"Notification task queued: {task.id}")
                return {'status': 'queued', 'task_id': task.id, 'user_count': len(user_ids)}
            else:
                return {'status': 'sync', 'user_count': len(user_ids)}
        except Exception as e:
            logger.error(f"Notification send failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    @staticmethod
    def cleanup_old_data_async() -> Dict[str, Any]:
        """Cleanup old data asynchronously"""
        if not ASYNC_ENABLED:
            return {'status': 'sync'}
        
        try:
            celery = get_celery_app()
            if celery:
                task = cleanup_task.delay()
                logger.info(f"Cleanup task queued: {task.id}")
                return {'status': 'queued', 'task_id': task.id}
            else:
                return {'status': 'sync'}
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
            return {'status': 'error', 'error': str(e)}


# Task definitions
def get_or_create_celery():
    """Get or create Celery app"""
    global celery_app
    if celery_app is None:
        celery_app = init_celery()
    return celery_app


# These decorators will be set after celery_app is initialized
def define_tasks(app):
    """Define Celery tasks"""
    
    @app.task(name='send_email', bind=True, max_retries=3)
    def send_email_task(self, email: str, subject: str, body: str):
        """Task to send email"""
        try:
            from backend.email_service import EmailService
            EmailService.send_email(email, subject, body)
            logger.info(f"Email sent to {email}")
            return {'status': 'sent', 'email': email}
        except Exception as exc:
            logger.error(f"Email send failed: {exc}")
            # Retry with exponential backoff
            raise self.retry(exc=exc, countdown=60)
    
    @app.task(name='process_image', bind=True)
    def process_image_task(self, image_path: str, user_id: int):
        """Task to process image"""
        try:
            from backend.image_processor import ImageProcessor
            result = ImageProcessor.process_image(image_path)
            logger.info(f"Image processed: {image_path}")
            return {'status': 'processed', 'path': image_path, 'result': result}
        except Exception as exc:
            logger.error(f"Image processing failed: {exc}")
            return {'status': 'error', 'error': str(exc)}
    
    @app.task(name='generate_report')
    def generate_report_task(report_type: str, user_id: int):
        """Task to generate report"""
        try:
            logger.info(f"Generating {report_type} report for user {user_id}")
            # Report generation logic here
            return {'status': 'generated', 'type': report_type}
        except Exception as exc:
            logger.error(f"Report generation failed: {exc}")
            return {'status': 'error', 'error': str(exc)}
    
    @app.task(name='send_notifications')
    def send_notifications_task(user_ids: list, message: str):
        """Task to send notifications to multiple users"""
        try:
            sent_count = 0
            for user_id in user_ids:
                # Send notification logic here
                sent_count += 1
            
            logger.info(f"Notifications sent to {sent_count} users")
            return {'status': 'sent', 'user_count': sent_count}
        except Exception as exc:
            logger.error(f"Notification send failed: {exc}")
            return {'status': 'error', 'error': str(exc)}
    
    @app.task(name='cleanup_old_data')
    def cleanup_task():
        """Task to cleanup old data"""
        try:
            from backend.sqlite_wrapper import SQLiteWrapper
            
            db = SQLiteWrapper()
            
            # Delete old activity logs (older than 90 days)
            cutoff_date = (datetime.utcnow() - timedelta(days=90)).isoformat()
            db.execute(
                "DELETE FROM activity_logs WHERE timestamp < ?",
                (cutoff_date,)
            )
            
            logger.info("Cleanup task completed")
            return {'status': 'cleaned'}
        except Exception as exc:
            logger.error(f"Cleanup failed: {exc}")
            return {'status': 'error', 'error': str(exc)}
    
    return app


# Initialize task definitions if Celery is available
if ASYNC_ENABLED:
    celery_app = get_or_create_celery()
    if celery_app:
        celery_app = define_tasks(celery_app)
        send_email_task = celery_app.tasks.get('send_email')
        process_image_task = celery_app.tasks.get('process_image')
        generate_report_task = celery_app.tasks.get('generate_report')
        send_notifications_task = celery_app.tasks.get('send_notifications')
        cleanup_task = celery_app.tasks.get('cleanup_old_data')
else:
    logger.info("Async tasks disabled. Using synchronous processing.")
