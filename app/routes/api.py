"""
REST API Blueprint — JWT-protected endpoints
All responses are JSON. Use Postman or curl to test.
"""
from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required
from app import db
from app.models.user import User
from app.models.project import Project
from app.models.task import Task
import jwt
import datetime
from functools import wraps
from config import Config

api_bp = Blueprint('api', __name__)

# ── JWT Helper ────────────────────────────────────────────

def generate_token(user_id):
    payload = {
        'user_id': user_id,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24),
        'iat': datetime.datetime.utcnow()
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm='HS256')

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'error': 'Token missing'}), 401
        try:
            data = jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=['HS256'])
            current_api_user = User.query.get(data['user_id'])
            if not current_api_user:
                return jsonify({'error': 'User not found'}), 401
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401
        return f(current_api_user, *args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(current_api_user, *args, **kwargs):
        if not current_api_user.is_admin():
            return jsonify({'error': 'Admin access required'}), 403
        return f(current_api_user, *args, **kwargs)
    return decorated

# ── AUTH ENDPOINTS ────────────────────────────────────────

@api_bp.route('/auth/token', methods=['POST'])
def get_token():
    """POST /api/v1/auth/token  — Get JWT token"""
    data = request.get_json()
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password required'}), 400
    user = User.query.filter_by(email=data['email']).first()
    if not user or not user.check_password(data['password']):
        return jsonify({'error': 'Invalid credentials'}), 401
    token = generate_token(user.id)
    return jsonify({'token': token, 'user': user.to_dict()}), 200

# ── PROJECT ENDPOINTS ─────────────────────────────────────

@api_bp.route('/projects', methods=['GET'])
@token_required
def get_projects(current_api_user):
    """GET /api/v1/projects — List all projects for current user"""
    if current_api_user.is_admin():
        projects = Project.query.all()
    else:
        projects = Project.query.filter_by(owner_id=current_api_user.id).all()
    return jsonify([p.to_dict() for p in projects]), 200

@api_bp.route('/projects', methods=['POST'])
@token_required
def create_project(current_api_user):
    """POST /api/v1/projects — Create a new project"""
    data = request.get_json()
    if not data or not data.get('name'):
        return jsonify({'error': 'Project name is required'}), 400
    project = Project(
        name=data['name'],
        description=data.get('description', ''),
        owner_id=current_api_user.id
    )
    db.session.add(project)
    db.session.commit()
    return jsonify(project.to_dict()), 201

@api_bp.route('/projects/<int:project_id>', methods=['GET'])
@token_required
def get_project(current_api_user, project_id):
    """GET /api/v1/projects/<id> — Get single project with tasks"""
    project = Project.query.get_or_404(project_id)
    data = project.to_dict()
    data['tasks'] = [t.to_dict() for t in project.tasks]
    return jsonify(data), 200

@api_bp.route('/projects/<int:project_id>', methods=['DELETE'])
@token_required
def delete_project(current_api_user, project_id):
    """DELETE /api/v1/projects/<id>"""
    project = Project.query.get_or_404(project_id)
    if not current_api_user.is_admin() and project.owner_id != current_api_user.id:
        return jsonify({'error': 'Access denied'}), 403
    db.session.delete(project)
    db.session.commit()
    return jsonify({'message': 'Project deleted'}), 200

# ── TASK ENDPOINTS ────────────────────────────────────────

@api_bp.route('/projects/<int:project_id>/tasks', methods=['POST'])
@token_required
def create_task(current_api_user, project_id):
    """POST /api/v1/projects/<id>/tasks — Create task"""
    Project.query.get_or_404(project_id)
    data = request.get_json()
    if not data or not data.get('title'):
        return jsonify({'error': 'Task title is required'}), 400
    deadline = None
    if data.get('deadline'):
        try:
            deadline = datetime.datetime.fromisoformat(data['deadline'])
        except ValueError:
            return jsonify({'error': 'Invalid deadline format (use ISO 8601)'}), 400
    task = Task(
        title=data['title'],
        description=data.get('description', ''),
        priority=data.get('priority', 'medium'),
        status=data.get('status', 'todo'),
        assigned_to=data.get('assigned_to'),
        deadline=deadline,
        project_id=project_id
    )
    db.session.add(task)
    db.session.commit()
    return jsonify(task.to_dict()), 201

@api_bp.route('/tasks/<int:task_id>', methods=['PATCH'])
@token_required
def update_task(current_api_user, task_id):
    """PATCH /api/v1/tasks/<id> — Update task fields"""
    task = Task.query.get_or_404(task_id)
    data = request.get_json()
    if 'title' in data:
        task.title = data['title']
    if 'description' in data:
        task.description = data['description']
    if 'status' in data and data['status'] in ['todo', 'in_progress', 'done']:
        task.status = data['status']
    if 'priority' in data and data['priority'] in ['low', 'medium', 'high']:
        task.priority = data['priority']
    if 'assigned_to' in data:
        task.assigned_to = data['assigned_to']
    task.updated_at = datetime.datetime.utcnow()
    db.session.commit()
    return jsonify(task.to_dict()), 200

@api_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
@token_required
def delete_task(current_api_user, task_id):
    """DELETE /api/v1/tasks/<id>"""
    task = Task.query.get_or_404(task_id)
    db.session.delete(task)
    db.session.commit()
    return jsonify({'message': 'Task deleted'}), 200

@api_bp.route('/tasks/stats', methods=['GET'])
@token_required
def task_stats(current_api_user):
    """GET /api/v1/tasks/stats — Summary stats for current user's tasks"""
    tasks = Task.query.filter_by(assigned_to=current_api_user.id).all()
    return jsonify({
        'total': len(tasks),
        'todo': sum(1 for t in tasks if t.status == 'todo'),
        'in_progress': sum(1 for t in tasks if t.status == 'in_progress'),
        'done': sum(1 for t in tasks if t.status == 'done'),
        'overdue': sum(1 for t in tasks if t.is_overdue()),
        'high_priority': sum(1 for t in tasks if t.priority == 'high')
    }), 200

# ── ADMIN ENDPOINTS ───────────────────────────────────────

@api_bp.route('/admin/users', methods=['GET'])
@token_required
@admin_required
def list_users(current_api_user):
    """GET /api/v1/admin/users — Admin only: list all users"""
    users = User.query.all()
    return jsonify([u.to_dict() for u in users]), 200
