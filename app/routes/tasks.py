from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from datetime import datetime

tasks_bp = Blueprint('tasks', __name__)

@tasks_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.is_admin():
        projects = Project.query.all()
    else:
        projects = Project.query.filter_by(owner_id=current_user.id).all()

    # Dashboard stats
    all_task_ids = [t.id for p in projects for t in p.tasks]
    total_tasks = len(all_task_ids)
    my_tasks = Task.query.filter_by(assigned_to=current_user.id).all()
    todo_count = sum(1 for t in my_tasks if t.status == 'todo')
    in_progress_count = sum(1 for t in my_tasks if t.status == 'in_progress')
    done_count = sum(1 for t in my_tasks if t.status == 'done')
    overdue_count = sum(1 for t in my_tasks if t.is_overdue())

    return render_template('dashboard/index.html',
        projects=projects,
        my_tasks=my_tasks,
        total_tasks=total_tasks,
        todo_count=todo_count,
        in_progress_count=in_progress_count,
        done_count=done_count,
        overdue_count=overdue_count
    )

# ── PROJECTS ──────────────────────────────────────────────

@tasks_bp.route('/projects/new', methods=['GET', 'POST'])
@login_required
def new_project():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        if not name:
            flash('Project name is required.', 'danger')
            return render_template('tasks/new_project.html')
        project = Project(name=name, description=description, owner_id=current_user.id)
        db.session.add(project)
        db.session.commit()
        flash(f'Project "{name}" created.', 'success')
        return redirect(url_for('tasks.project_detail', project_id=project.id))
    return render_template('tasks/new_project.html')

@tasks_bp.route('/projects/<int:project_id>')
@login_required
def project_detail(project_id):
    project = Project.query.get_or_404(project_id)
    if not current_user.is_admin() and project.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('tasks.dashboard'))
    status_filter = request.args.get('status', 'all')
    priority_filter = request.args.get('priority', 'all')
    tasks = project.tasks
    if status_filter != 'all':
        tasks = [t for t in tasks if t.status == status_filter]
    if priority_filter != 'all':
        tasks = [t for t in tasks if t.priority == priority_filter]
    users = User.query.all()
    return render_template('tasks/project_detail.html',
        project=project, tasks=tasks, users=users,
        status_filter=status_filter, priority_filter=priority_filter)

@tasks_bp.route('/projects/<int:project_id>/delete', methods=['POST'])
@login_required
def delete_project(project_id):
    project = Project.query.get_or_404(project_id)
    if not current_user.is_admin() and project.owner_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('tasks.dashboard'))
    db.session.delete(project)
    db.session.commit()
    flash('Project deleted.', 'info')
    return redirect(url_for('tasks.dashboard'))

# ── TASKS ─────────────────────────────────────────────────

@tasks_bp.route('/projects/<int:project_id>/tasks/new', methods=['GET', 'POST'])
@login_required
def new_task(project_id):
    project = Project.query.get_or_404(project_id)
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        priority = request.form.get('priority', 'medium')
        assigned_to = request.form.get('assigned_to') or None
        deadline_str = request.form.get('deadline', '').strip()
        deadline = None
        if deadline_str:
            try:
                deadline = datetime.strptime(deadline_str, '%Y-%m-%d')
            except ValueError:
                flash('Invalid deadline format.', 'danger')
                return redirect(url_for('tasks.new_task', project_id=project_id))
        if not title:
            flash('Task title is required.', 'danger')
            return redirect(url_for('tasks.new_task', project_id=project_id))
        task = Task(
            title=title, description=description, priority=priority,
            assigned_to=int(assigned_to) if assigned_to else None,
            deadline=deadline, project_id=project_id
        )
        db.session.add(task)
        db.session.commit()
        flash(f'Task "{title}" created.', 'success')
        return redirect(url_for('tasks.project_detail', project_id=project_id))
    users = User.query.all()
    return render_template('tasks/new_task.html', project=project, users=users)

@tasks_bp.route('/tasks/<int:task_id>/status', methods=['POST'])
@login_required
def update_task_status(task_id):
    task = Task.query.get_or_404(task_id)
    new_status = request.form.get('status')
    if new_status in ['todo', 'in_progress', 'done']:
        task.status = new_status
        task.updated_at = datetime.utcnow()
        db.session.commit()
        flash('Task status updated.', 'success')
    return redirect(url_for('tasks.project_detail', project_id=task.project_id))

@tasks_bp.route('/tasks/<int:task_id>/delete', methods=['POST'])
@login_required
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)
    project_id = task.project_id
    db.session.delete(task)
    db.session.commit()
    flash('Task deleted.', 'info')
    return redirect(url_for('tasks.project_detail', project_id=project_id))
