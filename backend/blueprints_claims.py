"""
Claims Management Blueprint Module
Handles item claims, verification, approval, and rejection
"""

from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
import logging
from typing import Tuple, Optional, Dict, Any, List
from datetime import datetime

from backend.types_and_constants import ClaimStatus, ErrorMessages, SuccessMessages
from backend.validation_utils import InputSanitizer
from backend.helper_utils import TimeUtilities, SecurityUtilities
from backend.decorators import require_login, require_admin, handle_errors, validate_request_data
from backend.email_utils import EmailSender, EmailTemplates

logger = logging.getLogger(__name__)
claims_bp = Blueprint('claims', __name__)


class ClaimsService:
    """Service for handling claims operations"""
    
    def __init__(self, db):
        """
        Initialize claims service.
        
        Args:
            db: Database instance
        """
        self.db = db
    
    def create_claim(
        self,
        found_item_id: int,
        user_id: int,
        proof_description: str,
        proof_images: Optional[List[str]] = None
    ) -> Tuple[bool, Optional[str], Optional[Dict[str, Any]]]:
        """
        Create a claim for a found item.
        
        Args:
            found_item_id: ID of the found item
            user_id: ID of user submitting claim
            proof_description: Description of proof
            proof_images: List of proof image paths
            
        Returns:
            Tuple of (success, error_message, claim_data)
        """
        try:
            # Validate found item exists
            found_item = self.db.get_found_item(found_item_id)
            if not found_item:
                return False, ErrorMessages.ITEM_NOT_FOUND, None
            
            # Check if item already claimed
            existing_claims = self.db.execute_query(
                "SELECT * FROM claim_requests WHERE found_item_id = ? AND status IN ('approved', 'pending')",
                (found_item_id,)
            )
            
            if existing_claims:
                return False, "This item already has a pending or approved claim", None
            
            # Create claim
            claim_code = SecurityUtilities.generate_claim_code()
            proof_images_str = ','.join(proof_images) if proof_images else ''
            
            claim = self.db.execute_insert(
                """
                INSERT INTO claim_requests 
                (found_item_id, user_id, claim_code, proof_description, proof_images, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    found_item_id,
                    user_id,
                    claim_code,
                    InputSanitizer.sanitize_text(proof_description),
                    proof_images_str,
                    ClaimStatus.PENDING,
                    TimeUtilities.utc_now()
                )
            )
            
            logger.info(f"[CLAIMS] Claim created: {claim} for item: {found_item_id} by user: {user_id}")
            
            # Notify item owner
            item_owner = self.db.get_user_by_id(found_item['user_id'])
            if item_owner:
                claimant = self.db.get_user_by_id(user_id)
                EmailSender.send(
                    to_email=item_owner.get('email'),
                    subject=f"New Claim Received for {found_item.get('title')}",
                    html_body=EmailTemplates.claim_received_notification(
                        item_owner.get('full_name', 'User'),
                        found_item.get('title'),
                        claimant.get('full_name', 'Someone') if claimant else 'Someone'
                    )
                )
            
            return True, None, {'id': claim, 'claim_code': claim_code}
        except Exception as e:
            logger.error(f"[CLAIMS] Error creating claim: {str(e)}")
            return False, ErrorMessages.DATABASE_ERROR, None
    
    def get_user_claims(self, user_id: int, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get all claims for a user.
        
        Args:
            user_id: User ID
            status: Optional status filter (pending, approved, rejected)
            
        Returns:
            List of claims
        """
        try:
            if status:
                claims = self.db.execute_query(
                    "SELECT * FROM claim_requests WHERE user_id = ? AND status = ?",
                    (user_id, status)
                )
            else:
                claims = self.db.execute_query(
                    "SELECT * FROM claim_requests WHERE user_id = ?",
                    (user_id,)
                )
            
            return claims or []
        except Exception as e:
            logger.error(f"[CLAIMS] Error getting user claims: {str(e)}")
            return []
    
    def get_item_claims(self, item_id: int) -> List[Dict[str, Any]]:
        """
        Get all claims for an item.
        
        Args:
            item_id: Item ID
            
        Returns:
            List of claims
        """
        try:
            claims = self.db.execute_query(
                "SELECT * FROM claim_requests WHERE found_item_id = ?",
                (item_id,)
            )
            return claims or []
        except Exception as e:
            logger.error(f"[CLAIMS] Error getting item claims: {str(e)}")
            return []
    
    def approve_claim(
        self,
        claim_id: int,
        admin_id: int,
        notes: Optional[str] = None
    ) -> Tuple[bool, Optional[str], Optional[Dict[str, Any]]]:
        """
        Approve a claim (admin only).
        
        Args:
            claim_id: Claim ID to approve
            admin_id: Admin user ID performing action
            notes: Optional notes for approval
            
        Returns:
            Tuple of (success, error_message, claim_data)
        """
        try:
            # Get claim
            claim = self.db.execute_query(
                "SELECT * FROM claim_requests WHERE id = ?",
                (claim_id,),
                fetch_one=True
            )
            
            if not claim:
                return False, "Claim not found", None
            
            if claim['status'] != ClaimStatus.PENDING:
                return False, f"Cannot approve {claim['status']} claim", None
            
            # Update claim status
            self.db.execute_update(
                "UPDATE claim_requests SET status = ?, resolved_at = ? WHERE id = ?",
                (ClaimStatus.APPROVED, TimeUtilities.utc_now(), claim_id)
            )
            
            logger.info(f"[CLAIMS] Claim approved: {claim_id} by admin: {admin_id}")
            
            # Update found item status
            self.db.execute_update(
                "UPDATE found_items SET status = ? WHERE id = ?",
                ('claimed', claim.get('found_item_id'))
            )
            
            # Send approval email to claimant
            claimant = self.db.get_user_by_id(claim.get('user_id'))
            found_item = self.db.get_found_item(claim.get('found_item_id'))
            
            if claimant and found_item:
                EmailSender.send(
                    to_email=claimant.get('email'),
                    subject=f"Claim Approved - {found_item.get('title')}",
                    html_body=EmailTemplates.claim_approved_notification(
                        claimant.get('full_name', 'User'),
                        found_item.get('title'),
                        claimant.get('email')
                    )
                )
            
            return True, None, {'status': ClaimStatus.APPROVED}
        except Exception as e:
            logger.error(f"[CLAIMS] Error approving claim: {str(e)}")
            return False, ErrorMessages.DATABASE_ERROR, None
    
    def reject_claim(
        self,
        claim_id: int,
        admin_id: int,
        reason: Optional[str] = None
    ) -> Tuple[bool, Optional[str], Optional[Dict[str, Any]]]:
        """
        Reject a claim (admin only).
        
        Args:
            claim_id: Claim ID to reject
            admin_id: Admin user ID performing action
            reason: Optional rejection reason
            
        Returns:
            Tuple of (success, error_message, claim_data)
        """
        try:
            # Get claim
            claim = self.db.execute_query(
                "SELECT * FROM claim_requests WHERE id = ?",
                (claim_id,),
                fetch_one=True
            )
            
            if not claim:
                return False, "Claim not found", None
            
            if claim['status'] != ClaimStatus.PENDING:
                return False, f"Cannot reject {claim['status']} claim", None
            
            # Update claim status
            self.db.execute_update(
                "UPDATE claim_requests SET status = ?, resolved_at = ? WHERE id = ?",
                (ClaimStatus.REJECTED, TimeUtilities.utc_now(), claim_id)
            )
            
            logger.info(f"[CLAIMS] Claim rejected: {claim_id} by admin: {admin_id}")
            
            # Send rejection email to claimant
            claimant = self.db.get_user_by_id(claim.get('user_id'))
            found_item = self.db.get_found_item(claim.get('found_item_id'))
            
            if claimant and found_item:
                subject = f"Claim Rejected - {found_item.get('title')}"
                body = f"""
                <html><body style="font-family:Arial,sans-serif;">
                <p>Hi {claimant.get('full_name', 'User')},</p>
                <p>Unfortunately, your claim for <strong>{found_item.get('title')}</strong> has been rejected.</p>
                {f'<p><strong>Reason:</strong> {reason}</p>' if reason else ''}
                <p>You may submit a new claim if you have additional proof.</p>
                </body></html>
                """
                EmailSender.send(
                    to_email=claimant.get('email'),
                    subject=subject,
                    html_body=body
                )
            
            return True, None, {'status': ClaimStatus.REJECTED}
        except Exception as e:
            logger.error(f"[CLAIMS] Error rejecting claim: {str(e)}")
            return False, ErrorMessages.DATABASE_ERROR, None


@claims_bp.route('/claim-item/<int:item_id>', methods=['GET', 'POST'])
@require_login
@handle_errors
def submit_claim(item_id: int) -> Any:
    """
    Submit a claim for a found item.
    
    Args:
        item_id: ID of found item to claim
        
    Returns:
        Rendered template or redirect
    """
    user_id = int(session.get('user_id'))
    
    from backend.sqlite_wrapper import SQLiteWrapper
    db = SQLiteWrapper()
    
    # Get the found item
    found_item = db.get_found_item(item_id)
    if not found_item:
        return render_template('404.html'), 404
    
    # Check if user is the owner
    if found_item.get('user_id') == user_id:
        return render_template('403.html'), 403
    
    if request.method == 'POST':
        proof_description = request.form.get('proof_description', '').strip()
        
        if not proof_description:
            return render_template(
                'claim_item.html',
                item=found_item,
                error='Please provide proof of ownership'
            )
        
        # Create claim
        service = ClaimsService(db)
        success, error, claim = service.create_claim(
            found_item_id=item_id,
            user_id=user_id,
            proof_description=proof_description
        )
        
        if not success:
            return render_template(
                'claim_item.html',
                item=found_item,
                error=error
            )
        
        logger.info(f"[CLAIM] Claim submitted for item {item_id} by user {user_id}")
        
        return render_template(
            'claim_success.html',
            claim_code=claim.get('claim_code'),
            item=found_item
        )
    
    return render_template('claim_item.html', item=found_item)


@claims_bp.route('/my-claims')
@require_login
@handle_errors
def my_claims() -> str:
    """
    Display user's claims.
    
    Returns:
        Rendered template with user's claims
    """
    user_id = int(session.get('user_id'))
    
    from backend.sqlite_wrapper import SQLiteWrapper
    db = SQLiteWrapper()
    service = ClaimsService(db)
    
    # Get user's claims
    claims = service.get_user_claims(user_id)
    
    # Get claim details
    claims_details = []
    for claim in claims:
        found_item = db.get_found_item(claim.get('found_item_id'))
        claims_details.append({
            'claim': claim,
            'item': found_item
        })
    
    return render_template('my_claims.html', claims=claims_details)


@claims_bp.route('/admin/claims')
@require_admin
@handle_errors
def admin_claims() -> str:
    """
    Display pending claims for admin review.
    
    Returns:
        Rendered template with pending claims
    """
    from backend.sqlite_wrapper import SQLiteWrapper
    db = SQLiteWrapper()
    
    # Get pending claims
    pending_claims = db.execute_query(
        "SELECT * FROM claim_requests WHERE status = ?",
        (ClaimStatus.PENDING,)
    ) or []
    
    # Get claim details
    claims_details = []
    for claim in pending_claims:
        found_item = db.get_found_item(claim.get('found_item_id'))
        claimant = db.get_user_by_id(claim.get('user_id'))
        claims_details.append({
            'claim': claim,
            'item': found_item,
            'claimant': claimant
        })
    
    return render_template('admin_claims.html', claims=claims_details)


@claims_bp.route('/admin/claim/<int:claim_id>/approve', methods=['POST'])
@require_admin
@handle_errors
def approve_claim(claim_id: int) -> Any:
    """
    Approve a claim (admin only).
    
    Args:
        claim_id: ID of claim to approve
        
    Returns:
        JSON response
    """
    admin_id = int(session.get('user_id'))
    notes = request.form.get('notes', '').strip()
    
    from backend.sqlite_wrapper import SQLiteWrapper
    db = SQLiteWrapper()
    service = ClaimsService(db)
    
    success, error, result = service.approve_claim(
        claim_id=claim_id,
        admin_id=admin_id,
        notes=notes
    )
    
    if not success:
        return jsonify({'error': error}), 400
    
    return jsonify({'status': 'approved'})


@claims_bp.route('/admin/claim/<int:claim_id>/reject', methods=['POST'])
@require_admin
@handle_errors
def reject_claim_route(claim_id: int) -> Any:
    """
    Reject a claim (admin only).
    
    Args:
        claim_id: ID of claim to reject
        
    Returns:
        JSON response
    """
    admin_id = int(session.get('user_id'))
    reason = request.form.get('reason', '').strip()
    
    from backend.sqlite_wrapper import SQLiteWrapper
    db = SQLiteWrapper()
    service = ClaimsService(db)
    
    success, error, result = service.reject_claim(
        claim_id=claim_id,
        admin_id=admin_id,
        reason=reason
    )
    
    if not success:
        return jsonify({'error': error}), 400
    
    return jsonify({'status': 'rejected'})
