from flask import Flask, render_template, request, redirect, url_for, flash, session
from datetime import datetime
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

CATEGORIES = ['Work', 'Study', 'Personal', 'Health', 'Shopping', 'Other']

def init_session():
    if 'tasks' not in session:
        session['tasks'] = []
        session['next_id'] = 1

def get_tasks():
    init_session()
    return session.get('tasks', [])

def save_tasks(tasks):
    session['tasks'] = tasks
    session.modified = True

def get_next_id():
    init_session()
    next_id = session.get('next_id', 1)
    session['next_id'] = next_id + 1
    session.modified = True
    return next_id

def is_overdue(deadline_str):
    if deadline_str:
        try:
            deadline = datetime.fromisoformat(deadline_str)
            return datetime.utcnow() > deadline
        except:
            return False
    return False

@app.route('/')
def index():
    sort_by = request.args.get('sort', 'date')
    category_filter = request.args.get('category', 'All')
    search_query = request.args.get('search', '').lower()
    show_completed = request.args.get('show_completed', 'true') == 'true'
    
    tasks = get_tasks()
    
    filtered_tasks = []
    for task in tasks:
        if category_filter != 'All' and task['category'] != category_filter:
            continue
        
        if search_query and search_query not in task['content'].lower():
            continue
        
        if not show_completed and task['completed']:
            continue
        
        filtered_tasks.append(task)
    
    if sort_by == 'date':
        filtered_tasks.sort(key=lambda x: x['date_created'], reverse=True)
    elif sort_by == 'deadline':
        filtered_tasks.sort(key=lambda x: (x['deadline'] is None, x['deadline'] or ''))
    elif sort_by == 'category':
        filtered_tasks.sort(key=lambda x: x['category'])
    
    return render_template(
        'index.html',
        tasks=filtered_tasks,
        categories=CATEGORIES,
        current_sort=sort_by,
        current_category=category_filter,
        current_search=request.args.get('search', ''),
        show_completed=show_completed
    )

@app.route('/add', methods=['POST'])
def add_task():
    content = request.form.get('content', '').strip()
    category = request.form.get('category', 'Personal')
    deadline_str = request.form.get('deadline', '')
    
    if not content:
        flash('Task content cannot be empty', 'error')
        return redirect(url_for('index'))
    
    if category not in CATEGORIES:
        flash('Invalid category', 'error')
        return redirect(url_for('index'))
    
    deadline = None
    if deadline_str:
        try:
            deadline = datetime.fromisoformat(deadline_str)
            if deadline < datetime.utcnow():
                flash('Deadline cannot be in the past', 'error')
                return redirect(url_for('index'))
            deadline = deadline_str
        except ValueError:
            flash('Invalid deadline format', 'error')
            return redirect(url_for('index'))
    
    tasks = get_tasks()
    new_task = {
        'id': get_next_id(),
        'content': content,
        'category': category,
        'deadline': deadline,
        'completed': False,
        'date_created': datetime.utcnow().isoformat()
    }
    
    tasks.append(new_task)
    save_tasks(tasks)
    flash('Task added successfully!', 'success')
    
    return redirect(url_for('index'))

@app.route('/update/<int:task_id>', methods=['GET', 'POST'])
def update_task(task_id):
    tasks = get_tasks()
    task = next((t for t in tasks if t['id'] == task_id), None)
    
    if not task:
        flash('Task not found', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        content = request.form.get('content', '').strip()
        category = request.form.get('category', 'Personal')
        deadline_str = request.form.get('deadline', '')
        
        if not content:
            flash('Task content cannot be empty', 'error')
            return render_template('update.html', task=task, categories=CATEGORIES)
        
        task['content'] = content
        task['category'] = category
        
        if deadline_str:
            try:
                deadline = datetime.fromisoformat(deadline_str)
                if deadline < datetime.utcnow():
                    flash('Deadline cannot be in the past', 'error')
                    return render_template('update.html', task=task, categories=CATEGORIES)
                task['deadline'] = deadline_str
            except ValueError:
                flash('Invalid deadline format', 'error')
                return render_template('update.html', task=task, categories=CATEGORIES)
        else:
            task['deadline'] = None
        
        save_tasks(tasks)
        flash('Task updated successfully!', 'success')
        return redirect(url_for('index'))
    
    if task['deadline']:
        try:
            deadline_obj = datetime.fromisoformat(task['deadline'])
            task['deadline_formatted'] = deadline_obj.strftime('%Y-%m-%dT%H:%M')
        except:
            task['deadline_formatted'] = ''
    else:
        task['deadline_formatted'] = ''
    
    return render_template('update.html', task=task, categories=CATEGORIES)

@app.route('/delete/<int:task_id>')
def delete_task(task_id):
    tasks = get_tasks()
    tasks = [t for t in tasks if t['id'] != task_id]
    save_tasks(tasks)
    flash('Task deleted successfully!', 'success')
    return redirect(url_for('index'))

@app.route('/toggle/<int:task_id>')
def toggle_task(task_id):
    tasks = get_tasks()
    task = next((t for t in tasks if t['id'] == task_id), None)
    
    if task:
        task['completed'] = not task['completed']
        save_tasks(tasks)
        flash('Task status updated!', 'success')
    
    return redirect(url_for('index'))

@app.template_filter('format_date')
def format_date(date_str):
    try:
        date_obj = datetime.fromisoformat(date_str)
        return date_obj.strftime('%b %d, %Y')
    except:
        return date_str

@app.template_filter('format_datetime')
def format_datetime(date_str):
    try:
        date_obj = datetime.fromisoformat(date_str)
        return date_obj.strftime('%b %d, %Y %H:%M')
    except:
        return date_str

@app.template_filter('is_overdue')
def check_overdue(task):
    if task.get('deadline') and not task.get('completed'):
        return is_overdue(task['deadline'])
    return False

if __name__ == '__main__':
    app.run(debug=True)
