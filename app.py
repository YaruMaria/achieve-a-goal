from flask import Flask, render_template, request, redirect, url_for, jsonify
import json
import os
from datetime import datetime, timedelta
import calendar
from dateutil.relativedelta import relativedelta

app = Flask(__name__)

DATA_FILE = 'goals_data.json'


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {'goals': [], 'next_id': 1}


def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_calendar(year, month):
    """Генерирует календарь на указанный месяц"""
    cal = calendar.monthcalendar(year, month)
    month_name = calendar.month_name[month]

    return {
        'year': year,
        'month': month,
        'month_name': month_name,
        'weeks': cal,
    }


@app.route('/')
@app.route('/<int:year>/<int:month>')
def index(year=None, month=None):
    data = load_data()

    # Если дата не указана, берем текущую
    if year is None or month is None:
        now = datetime.now()
        year = now.year
        month = now.month

    # Получаем календарь
    calendar_data = get_calendar(year, month)

    # Навигация по месяцам
    current_date = datetime(year, month, 1)
    prev_month = current_date - relativedelta(months=1)
    next_month = current_date + relativedelta(months=1)

    # Сортируем цели по дедлайну
    goals = sorted(data['goals'], key=lambda x: x.get('deadline', '9999-12-31'))

    # Добавляем информацию о дедлайнах для календаря
    deadlines_by_date = {}
    today_date = datetime.now().date()

    for goal in goals:
        if goal.get('deadline'):
            try:
                # Парсим дату дедлайна - берем только дату без времени
                deadline_full = datetime.fromisoformat(goal['deadline'])
                deadline_date = deadline_full.date()
                date_key = deadline_date.strftime('%Y-%m-%d')

                if date_key not in deadlines_by_date:
                    deadlines_by_date[date_key] = []

                # Вычисляем разницу в днях
                days_diff = (deadline_date - today_date).days

                # Определяем статус
                if days_diff < 0:
                    status = 'passed'
                elif days_diff == 0:
                    status = 'today'
                elif days_diff <= 3:
                    status = 'soon'
                else:
                    status = 'upcoming'

                deadlines_by_date[date_key].append({
                    'title': goal['title'],
                    'id': goal['id'],
                    'status': status,
                    'days_diff': days_diff,
                    'deadline_date': deadline_date.strftime('%d.%m.%Y')
                })
            except Exception as e:
                print(f"Ошибка при обработке даты {goal.get('deadline')}: {e}")
                pass

    return render_template('index.html',
                           goals=goals,
                           calendar=calendar_data,
                           prev_month=prev_month,
                           next_month=next_month,
                           deadlines_by_date=deadlines_by_date,
                           current_date=current_date,
                           today_date=today_date)


@app.route('/create_goal', methods=['POST'])
def create_goal():
    data = load_data()
    title = request.form.get('title')
    deadline_str = request.form.get('deadline')
    description = request.form.get('description', '')

    if title and deadline_str:
        try:
            # Преобразуем дату из формы в ISO формат
            deadline_dt = datetime.fromisoformat(deadline_str)
            # Сохраняем в ISO формате
            deadline_iso = deadline_dt.isoformat()

            new_goal = {
                'id': data['next_id'],
                'title': title,
                'description': description,
                'deadline': deadline_iso,
                'progress_items': [],
                'created_at': datetime.now().isoformat(),
                'status': 'active'
            }
            data['goals'].append(new_goal)
            data['next_id'] += 1
            save_data(data)
        except Exception as e:
            print(f"Ошибка при создании цели: {e}")

    return redirect(url_for('index'))


@app.route('/goal/<int:goal_id>')
def goal_detail(goal_id):
    data = load_data()
    goal = next((g for g in data['goals'] if g['id'] == goal_id), None)
    if goal:
        # Форматируем дату для отображения
        if goal.get('deadline'):
            try:
                deadline_dt = datetime.fromisoformat(goal['deadline'])
                goal['deadline_formatted'] = deadline_dt.strftime('%d.%m.%Y %H:%M')
            except:
                goal['deadline_formatted'] = goal['deadline']
        return render_template('goal_detail.html', goal=goal)
    return redirect(url_for('index'))


@app.route('/add_progress/<int:goal_id>', methods=['POST'])
def add_progress(goal_id):
    data = load_data()
    goal = next((g for g in data['goals'] if g['id'] == goal_id), None)

    if goal:
        description = request.form.get('description')
        if description:
            progress_item = {
                'id': len(goal['progress_items']) + 1,
                'description': description,
                'date': datetime.now().strftime('%d.%m.%Y %H:%M'),
                'completed': False  # Добавляем поле для отметки выполнения
            }
            goal['progress_items'].append(progress_item)

            if len(goal['progress_items']) >= 3 and goal['status'] == 'active':
                goal['status'] = 'in_progress'

            save_data(data)

    return redirect(url_for('goal_detail', goal_id=goal_id))


@app.route('/toggle_progress/<int:goal_id>/<int:progress_id>', methods=['POST'])
def toggle_progress(goal_id, progress_id):
    data = load_data()
    goal = next((g for g in data['goals'] if g['id'] == goal_id), None)

    if goal:
        for item in goal['progress_items']:
            if item['id'] == progress_id:
                item['completed'] = not item.get('completed', False)
                break
        save_data(data)

    return redirect(url_for('goal_detail', goal_id=goal_id))


@app.route('/delete_progress/<int:goal_id>/<int:progress_id>', methods=['POST'])
def delete_progress(goal_id, progress_id):
    data = load_data()
    goal = next((g for g in data['goals'] if g['id'] == goal_id), None)

    if goal:
        goal['progress_items'] = [p for p in goal['progress_items'] if p['id'] != progress_id]
        save_data(data)

    return redirect(url_for('goal_detail', goal_id=goal_id))


@app.route('/delete_goal/<int:goal_id>', methods=['POST'])
def delete_goal(goal_id):
    data = load_data()
    data['goals'] = [g for g in data['goals'] if g['id'] != goal_id]
    save_data(data)
    return redirect(url_for('index'))


@app.route('/complete_goal/<int:goal_id>', methods=['POST'])
def complete_goal(goal_id):
    data = load_data()
    goal = next((g for g in data['goals'] if g['id'] == goal_id), None)
    if goal:
        goal['status'] = 'completed'
        save_data(data)
    return redirect(url_for('index'))


@app.route('/api/stats')
def api_stats():
    data = load_data()
    total = len(data['goals'])
    completed = len([g for g in data['goals'] if g.get('status') == 'completed'])
    in_progress = len([g for g in data['goals'] if g.get('status') == 'in_progress'])
    total_steps = sum(len(g.get('progress_items', [])) for g in data['goals'])
    completed_steps = sum(
        sum(1 for item in g.get('progress_items', []) if item.get('completed', False))
        for g in data['goals']
    )

    return jsonify({
        'total': total,
        'completed': completed,
        'in_progress': in_progress,
        'total_steps': total_steps,
        'completed_steps': completed_steps
    })


if __name__ == '__main__':
    app.run(debug=True)