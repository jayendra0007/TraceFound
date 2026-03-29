"""
Database Admin Blueprint - Real-Time Database Monitoring Dashboard
Shows live database operations, tables, data, and analytics
"""

import logging
from datetime import datetime as dt
from flask import Blueprint, render_template, request, jsonify, session, abort, current_app
from functools import wraps
import json

logger = logging.getLogger(__name__)


def create_db_admin_blueprint(get_db):
    """
    Create the database admin blueprint
    
    Args:
        get_db: Function to get database instance
    """
    db_admin = Blueprint('db_admin', __name__, url_prefix='/database')

    def require_admin(f):
        """Decorator to require admin access"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if "user_id" not in session or session.get("user_role") != "admin":
                logger.warning(f"Unauthorized database admin access attempt")
                abort(403)
            return f(*args, **kwargs)
        return decorated_function

    @db_admin.route('/', methods=['GET'])
    @require_admin
    def database_dashboard():
        """Main database dashboard"""
        try:
            db = get_db()
            
            # Get all tables
            cursor = db._connection.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            tables = [row[0] for row in cursor.fetchall()]
            
            # Get database file info
            import os
            db_path = 'instance/tracefound.db'
            db_size = os.path.getsize(db_path) if os.path.exists(db_path) else 0
            db_size_mb = db_size / (1024 * 1024)
            
            # Get overall stats
            stats = {}
            for table in tables:
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = cursor.fetchone()[0]
                    stats[table] = count
                except Exception as e:
                    logger.warning(f"Error counting table {table}: {e}")
                    stats[table] = 0
            
            logger.info(f"Database admin dashboard accessed - Tables: {len(tables)}, Size: {db_size_mb:.2f}MB")
            
            return render_template(
                'database_admin.html',
                tables=tables,
                stats=stats,
                db_size_mb=db_size_mb,
                total_tables=len(tables),
                page_title="Database Admin",
                active_page="database"
            )
        except Exception as e:
            logger.error(f"Error loading database dashboard: {e}")
            abort(500)

    @db_admin.route('/api/tables', methods=['GET'])
    @require_admin
    def get_tables():
        """Get all table names"""
        try:
            db = get_db()
            cursor = db._connection.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            tables = [row[0] for row in cursor.fetchall()]
            return jsonify({'success': True, 'tables': tables})
        except Exception as e:
            logger.error(f"Error fetching tables: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @db_admin.route('/api/table/<table_name>/schema', methods=['GET'])
    @require_admin
    def get_table_schema(table_name):
        """Get table schema/structure"""
        try:
            db = get_db()
            cursor = db._connection.cursor()
            
            # Validate table name to prevent SQL injection
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name = ?", (table_name,))
            if not cursor.fetchone():
                return jsonify({'success': False, 'error': 'Table not found'}), 404
            
            # Get schema
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()
            
            schema = []
            for col in columns:
                schema.append({
                    'id': col[0],
                    'name': col[1],
                    'type': col[2],
                    'not_null': col[3],
                    'default': col[4],
                    'pk': col[5]
                })
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            row_count = cursor.fetchone()[0]
            
            # Get table size
            cursor.execute(f"SELECT page_count * page_size FROM pragma_page_count(), pragma_page_size() WHERE name = '{table_name}'")
            
            return jsonify({
                'success': True,
                'table_name': table_name,
                'columns': schema,
                'row_count': row_count
            })
        except Exception as e:
            logger.error(f"Error getting schema for {table_name}: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @db_admin.route('/api/table/<table_name>/data', methods=['GET'])
    @require_admin
    def get_table_data(table_name):
        """Get table data with pagination and filtering"""
        try:
            db = get_db()
            cursor = db._connection.cursor()
            
            # Validate table name
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name = ?", (table_name,))
            if not cursor.fetchone():
                return jsonify({'success': False, 'error': 'Table not found'}), 404
            
            # Get pagination parameters
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 50, type=int)
            search = request.args.get('search', '').strip()
            sort_by = request.args.get('sort_by', '')
            sort_order = request.args.get('sort_order', 'ASC')
            
            # Validate sort order
            if sort_order.upper() not in ['ASC', 'DESC']:
                sort_order = 'ASC'
            
            # Build query
            query = f"SELECT * FROM {table_name}"
            where_clause = ""
            params = []
            
            if search:
                # Get columns for search
                cursor.execute(f"PRAGMA table_info({table_name})")
                columns = [col[1] for col in cursor.fetchall()]
                
                # Search in text columns
                search_conditions = []
                for col in columns:
                    search_conditions.append(f"{col} LIKE ?")
                    params.append(f"%{search}%")
                
                where_clause = " WHERE " + " OR ".join(search_conditions)
            
            # Add sorting
            if sort_by:
                cursor.execute(f"PRAGMA table_info({table_name})")
                valid_columns = [col[1] for col in cursor.fetchall()]
                if sort_by in valid_columns:
                    query += f" ORDER BY {sort_by} {sort_order}"
            
            # Get total count
            count_query = f"SELECT COUNT(*) FROM {table_name}" + where_clause
            cursor.execute(count_query, params)
            total_count = cursor.fetchone()[0]
            
            # Get paginated data
            offset = (page - 1) * per_page
            data_query = query + where_clause + f" LIMIT ? OFFSET ?"
            params.extend([per_page, offset])
            
            cursor.execute(data_query, params)
            cols = [description[0] for description in cursor.description]
            rows = [dict(zip(cols, row)) for row in cursor.fetchall()]
            
            total_pages = (total_count + per_page - 1) // per_page
            
            logger.info(f"Table {table_name} queried - Page: {page}, Search: {search or 'None'}")
            
            return jsonify({
                'success': True,
                'table_name': table_name,
                'columns': cols,
                'rows': rows,
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total_count': total_count,
                    'total_pages': total_pages
                }
            })
        except Exception as e:
            logger.error(f"Error fetching data from {table_name}: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @db_admin.route('/api/table/<table_name>/row/<row_id>', methods=['GET'])
    @require_admin
    def get_row_details(table_name, row_id):
        """Get detailed view of a specific row"""
        try:
            db = get_db()
            cursor = db._connection.cursor()
            
            # Validate table
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name = ?", (table_name,))
            if not cursor.fetchone():
                return jsonify({'success': False, 'error': 'Table not found'}), 404
            
            # Get primary key column
            cursor.execute(f"PRAGMA table_info({table_name})")
            pk_column = None
            for col in cursor.fetchall():
                if col[5] == 1:  # pk field
                    pk_column = col[1]
                    break
            
            if not pk_column:
                return jsonify({'success': False, 'error': 'Table has no primary key'}), 400
            
            # Get row
            cursor.execute(f"SELECT * FROM {table_name} WHERE {pk_column} = ?", (row_id,))
            cols = [description[0] for description in cursor.description]
            row = cursor.fetchone()
            
            if not row:
                return jsonify({'success': False, 'error': 'Row not found'}), 404
            
            row_data = dict(zip(cols, row))
            
            return jsonify({
                'success': True,
                'row': row_data
            })
        except Exception as e:
            logger.error(f"Error fetching row details: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @db_admin.route('/api/stats', methods=['GET'])
    @require_admin
    def get_database_stats():
        """Get comprehensive database statistics"""
        try:
            db = get_db()
            cursor = db._connection.cursor()
            
            # Get all tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            tables = [row[0] for row in cursor.fetchall()]
            
            # Calculate stats
            total_rows = 0
            table_stats = {}
            
            for table in tables:
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = cursor.fetchone()[0]
                    table_stats[table] = count
                    total_rows += count
                except Exception as e:
                    logger.warning(f"Error counting {table}: {e}")
            
            # Get database file size
            import os
            db_path = 'instance/tracefound.db'
            db_size = os.path.getsize(db_path) if os.path.exists(db_path) else 0
            
            # Get activity log stats
            try:
                cursor.execute("SELECT COUNT(*) FROM activity_logs")
                activity_count = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(DISTINCT actor) FROM activity_logs")
                unique_actors = cursor.fetchone()[0]
            except:
                activity_count = 0
                unique_actors = 0
            
            # Get user stats
            try:
                cursor.execute("SELECT COUNT(*) FROM users")
                total_users = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM users WHERE role = ?", ("admin",))
                admin_count = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM users WHERE is_blocked = ?", (1,))
                blocked_users = cursor.fetchone()[0]
            except:
                total_users = admin_count = blocked_users = 0
            
            # Get item stats
            try:
                cursor.execute("SELECT COUNT(*) FROM lost_items")
                lost_items = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM found_items")
                found_items = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM claim_requests")
                claims = cursor.fetchone()[0]
            except:
                lost_items = found_items = claims = 0
            
            return jsonify({
                'success': True,
                'database': {
                    'total_tables': len(tables),
                    'total_rows': total_rows,
                    'size_mb': db_size / (1024 * 1024),
                    'size_bytes': db_size
                },
                'activity': {
                    'total_logs': activity_count,
                    'unique_actors': unique_actors
                },
                'users': {
                    'total': total_users,
                    'admins': admin_count,
                    'blocked': blocked_users
                },
                'items': {
                    'lost': lost_items,
                    'found': found_items,
                    'claims': claims
                },
                'tables': table_stats
            })
        except Exception as e:
            logger.error(f"Error getting database stats: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @db_admin.route('/api/export/<table_name>', methods=['GET'])
    @require_admin
    def export_table_data(table_name):
        """Export table data as JSON"""
        try:
            import csv
            import io
            from flask import Response
            
            db = get_db()
            cursor = db._connection.cursor()
            
            # Validate table
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name = ?", (table_name,))
            if not cursor.fetchone():
                return jsonify({'success': False, 'error': 'Table not found'}), 404
            
            # Get all data
            cursor.execute(f"SELECT * FROM {table_name}")
            cols = [description[0] for description in cursor.description]
            rows = cursor.fetchall()
            
            # Create CSV
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=cols)
            writer.writeheader()
            
            for row in rows:
                writer.writerow(dict(zip(cols, row)))
            
            filename = f"{table_name}_{dt.now().strftime('%Y%m%d_%H%M%S')}.csv"
            
            return Response(
                output.getvalue(),
                mimetype="text/csv",
                headers={"Content-Disposition": f"attachment;filename={filename}"}
            )
        except Exception as e:
            logger.error(f"Error exporting {table_name}: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    @db_admin.route('/api/query', methods=['POST'])
    @require_admin
    def execute_custom_query():
        """Execute custom SQL query (READ-ONLY)"""
        try:
            data = request.get_json()
            query = data.get('query', '').strip()
            
            if not query:
                return jsonify({'success': False, 'error': 'Query is required'}), 400
            
            # Prevent write operations
            forbidden_keywords = ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'CREATE', 'ALTER']
            query_upper = query.upper()
            
            if any(keyword in query_upper for keyword in forbidden_keywords):
                logger.warning(f"Attempted write operation in query: {query}")
                return jsonify({'success': False, 'error': 'Only SELECT queries are allowed'}), 400
            
            db = get_db()
            cursor = db._connection.cursor()
            cursor.execute(query)
            
            cols = [description[0] for description in cursor.description]
            rows = [dict(zip(cols, row)) for row in cursor.fetchall()]
            
            logger.info(f"Custom query executed - Rows returned: {len(rows)}")
            
            return jsonify({
                'success': True,
                'columns': cols,
                'rows': rows,
                'row_count': len(rows)
            })
        except Exception as e:
            logger.error(f"Error executing query: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500

    return db_admin
