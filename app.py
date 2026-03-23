# app.py
from flask import Flask, render_template, request, redirect, url_for, jsonify
import json
import os
from datetime import datetime

app = Flask(__name__)

DATA_FILE = 'goals_data.json'


# Функция для загрузки данных из файла
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {'goals': [], 'next_id': 1}


# Функция для сохранения данных в файл
def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@app.route('/')
def index():
    data = load_data()
    return render_template('index.html', goals=data['goals'])


@app.route('/create_goal', methods=['POST'])
def create_goal():
    data = load_data()
    title = request.form.get('title')
    deadline = request.form.get('deadline')

    if title and deadline:
        new_goal = {
            'id': data['next_id'],
            'title': title,
            'deadline': deadline,
            'progress_items': [],
            'created_at': datetime.now().isoformat()
        }
        data['goals'].append(new_goal)
        data['next_id'] += 1
        save_data(data)

    return redirect(url_for('index'))


@app.route('/goal/<int:goal_id>')
def goal_detail(goal_id):
    data = load_data()
    goal = next((g for g in data['goals'] if g['id'] == goal_id), None)
    if goal:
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
                'date': datetime.now().strftime('%Y-%m-%d %H:%M')
            }
            goal['progress_items'].append(progress_item)
            save_data(data)

    return redirect(url_for('goal_detail', goal_id=goal_id))


@app.route('/delete_goal/<int:goal_id>', methods=['POST'])
def delete_goal(goal_id):
    data = load_data()
    data['goals'] = [g for g in data['goals'] if g['id'] != goal_id]
    save_data(data)
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True)