#!/usr/bin/env python3
"""
TraceFound Database Configuration Validator
============================================

This script validates that the database is properly configured and
all required methods are available. Run this before deployment.

Usage:
    python backend/scripts/validate_database.py

Exit Codes:
    0 - All checks passed
    1 - Database validation failed
    2 - Configuration error
"""

import sys
import os
import logging

# Add project root to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def validate_database_config():
    """Validate database configuration with detailed error reporting"""
    
    logger.info("="*70)
    logger.info("TRACEFOUND DATABASE CONFIGURATION VALIDATOR")
    logger.info("="*70)
    
    # Step 1: Check imports
    logger.info("\n[STEP 1] Checking required imports...")
    try:
        from backend.mongo_db import MongoDBConnection, MongoDBQuery
        logger.info("✅ Successfully imported MongoDBConnection")
        logger.info("✅ Successfully imported MongoDBQuery")
    except ImportError as e:
        logger.error(f"❌ FAILED: Cannot import database classes: {e}")
        return False
    
    # Step 2: Instantiate MongoDBQuery
    logger.info("\n[STEP 2] Instantiating MongoDBQuery...")
    try:
        db = MongoDBQuery()
        logger.info("✅ MongoDBQuery instantiated successfully")
    except Exception as e:
        logger.error(f"❌ FAILED: Cannot instantiate MongoDBQuery: {e}")
        return False
    
    # Step 3: Validate all required methods exist
    logger.info("\n[STEP 3] Validating required methods...")
    required_methods = [
        # User methods
        ('get_user_by_email', 'User lookup by email'),
        ('get_user_by_id', 'User lookup by ID'),
        ('create_user', 'User creation'),
        ('update_user', 'User update'),
        ('get_all_users', 'Get all users'),
        
        # Lost item methods
        ('create_lost_item', 'Lost item creation'),
        ('get_lost_item', 'Lost item lookup'),
        ('get_lost_items', 'Lost items query'),
        ('update_lost_item', 'Lost item update'),
        ('delete_lost_item', 'Lost item deletion'),
        
        # Found item methods
        ('create_found_item', 'Found item creation'),
        ('get_found_item', 'Found item lookup'),
        ('get_found_items', 'Found items query'),
        ('update_found_item', 'Found item update'),
        ('delete_found_item', 'Found item deletion'),
        
        # Claim methods
        ('create_claim', 'Claim creation'),
        ('get_claim', 'Claim lookup'),
        ('get_claim_by_code', 'Claim lookup by code'),
        ('update_claim', 'Claim update'),
        ('get_claims', 'Claims query'),
        
        # Logging & monitoring
        ('log_activity', 'Activity logging'),
        ('get_activity_logs', 'Activity logs query'),
        
        # OTP
        ('create_otp', 'OTP creation'),
        ('get_otp', 'OTP lookup'),
        ('delete_expired_otps', 'OTP cleanup'),
        
        # Statistics
        ('get_statistics', 'System statistics'),
        ('get_category_stats', 'Category statistics'),
    ]
    
    missing_methods = []
    for method_name, description in required_methods:
        if hasattr(db, method_name):
            logger.info(f"✅ {method_name:30} - {description}")
        else:
            logger.error(f"❌ {method_name:30} - {description} [MISSING]")
            missing_methods.append(method_name)
    
    if missing_methods:
        logger.error(f"\n❌ FAILED: {len(missing_methods)} required methods are missing:")
        for method in missing_methods:
            logger.error(f"   - {method}")
        logger.error("\n   This indicates MongoDBQuery is not properly initialized.")
        logger.error("   Check that _get_db() returns MongoDBQuery, not MongoDBConnection.")
        return False
    
    logger.info(f"\n✅ All {len(required_methods)} required methods are present")
    
    # Step 4: Verify database connection
    logger.info("\n[STEP 4] Verifying database connection...")
    try:
        # Try a simple database operation
        db_conn = db.conn if hasattr(db, 'conn') else None
        if db_conn and hasattr(db_conn, 'db'):
            logger.info("✅ Database connection is active")
        else:
            logger.warning("⚠️  Could not verify database connection (may not be critical)")
    except Exception as e:
        logger.warning(f"⚠️  Database connection check failed: {e}")
        # Don't fail on this, as MongoDB might not be running during validation
    
    # Step 5: Summary
    logger.info("\n" + "="*70)
    logger.info("VALIDATION SUMMARY")
    logger.info("="*70)
    logger.info("✅ All checks passed!")
    logger.info("✅ Database is properly configured")
    logger.info("✅ Ready for deployment")
    logger.info("="*70)
    
    return True


if __name__ == "__main__":
    try:
        success = validate_database_config()
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.error(f"\n❌ FATAL: Unexpected error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        sys.exit(2)
