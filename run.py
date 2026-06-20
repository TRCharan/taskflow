import os
from app import create_app, db
from app.models.user import User
from app.models.project import Project
from app.models.task import Task

app = create_app(os.environ.get('FLASK_ENV', 'development'))

@app.shell_context_processor
def make_shell_context():
    return {'db': db, 'User': User, 'Project': Project, 'Task': Task}

@app.cli.command('init-db')
def init_db():
    """Create all database tables."""
    db.create_all()
    print("Database tables created.")

@app.cli.command('seed-db')
def seed_db():
    """Seed database with sample data for testing."""
    db.create_all()
    if User.query.first():
        print("Database already seeded.")
        return

    # Admin user
    admin = User(username='admin', email='admin@taskflow.com', role='admin')
    admin.set_password('admin123')

    # Regular user
    user1 = User(username='charan', email='charan@taskflow.com', role='user')
    user1.set_password('user123')

    db.session.add_all([admin, user1])
    db.session.flush()

    # Sample project
    project = Project(
        name='Portfolio Development',
        description='Building TaskFlow and DataPulse for the portfolio.',
        owner_id=admin.id
    )
    db.session.add(project)
    db.session.flush()

    from datetime import datetime, timedelta
    tasks = [
        Task(title='Set up Flask application factory', status='done',   priority='high',   project_id=project.id, assigned_to=admin.id),
        Task(title='Design SQLAlchemy models',          status='done',   priority='high',   project_id=project.id, assigned_to=admin.id),
        Task(title='Build JWT REST API endpoints',      status='done',   priority='high',   project_id=project.id, assigned_to=user1.id),
        Task(title='Create Jinja2 dashboard templates', status='in_progress', priority='medium', project_id=project.id, assigned_to=user1.id),
        Task(title='Write README and API docs',         status='todo',   priority='medium', project_id=project.id, assigned_to=user1.id,
             deadline=datetime.utcnow() + timedelta(days=3)),
        Task(title='Deploy to Render / Railway',        status='todo',   priority='low',    project_id=project.id, assigned_to=admin.id,
             deadline=datetime.utcnow() + timedelta(days=7)),
    ]
    db.session.add_all(tasks)
    db.session.commit()
    print("Sample data seeded!")
    print("Admin → admin@taskflow.com / admin123")
    print("User  → charan@taskflow.com / user123")

if __name__ == '__main__':
    app.run(debug=True)
