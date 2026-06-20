from app import db
from datetime import datetime

class Project(db.Model):
    __tablename__ = 'projects'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationship
    tasks = db.relationship('Task', backref='project', lazy=True, cascade='all, delete-orphan')

    def task_summary(self):
        total = len(self.tasks)
        done = sum(1 for t in self.tasks if t.status == 'done')
        in_progress = sum(1 for t in self.tasks if t.status == 'in_progress')
        todo = sum(1 for t in self.tasks if t.status == 'todo')
        return {'total': total, 'done': done, 'in_progress': in_progress, 'todo': todo}

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'owner_id': self.owner_id,
            'task_summary': self.task_summary(),
            'created_at': self.created_at.isoformat()
        }

    def __repr__(self):
        return f'<Project {self.name}>'
