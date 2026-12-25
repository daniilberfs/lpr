import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'tactical-secret-2027')

# Надежное создание пути к БД
basedir = os.path.abspath(os.path.dirname(__file__))
db_dir = os.path.join(basedir, 'instance')
os.makedirs(db_dir, exist_ok=True)
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(db_dir, "site.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'admin_login'

# --- МОДЕЛИ ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)

class Content(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    page = db.Column(db.String(50), nullable=False)
    key = db.Column(db.String(100), nullable=False)
    value = db.Column(db.Text, nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- АВТОМАТИЧЕСКАЯ ИНИЦИАЛИЗАЦИЯ ---
def init_db():
    with app.app_context():
        db.create_all()
        if not User.query.first():
            db.session.add(User(username='admin', password_hash=generate_password_hash('admin123')))
            
            defaults = [
                ('index', 'hero_title', 'ВОЕННАЯ ПОЛИЦИЯ'),
                ('index', 'hero_sub', 'Элита правопорядка. Честь. Дисциплина.'),
                ('about', 'title', 'История и Миссия'),
                ('about', 'text', 'Мы — специализированная структура, обеспечивающая законность в Вооруженных Силах. Наша миссия: защита тех, кто защищает Родину.'),
                ('units', 'title', 'Боевой Состав'),
                ('join', 'title', 'ВСТУПИТЬ В РЯДЫ'),
                ('join', 'desc', 'Заполни анкету. Пройди отбор. Стань частью элиты.')
            ]
            for p, k, v in defaults:
                if not Content.query.filter_by(page=p, key=k).first():
                    db.session.add(Content(page=p, key=k, value=v))
            db.session.commit()
            print("✅ База данных и админ созданы успешно!")

init_db()

# --- МАРШРУТЫ САЙТА ---
@app.route("/")
def index():
    c = {x.key: x.value for x in Content.query.filter_by(page='index').all()}
    return render_template("index.html", **c)

@app.route("/about")
def about():
    c = {x.key: x.value for x in Content.query.filter_by(page='about').all()}
    return render_template("about.html", **c)

@app.route("/units")
def units():
    c = {x.key: x.value for x in Content.query.filter_by(page='units').all()}
    return render_template("units.html", **c)

@app.route("/join")
def join():
    c = {x.key: x.value for x in Content.query.filter_by(page='join').all()}
    return render_template("join.html", **c)

# API для AJAX переходов
@app.route("/api/content/<page>")
def api_content(page):
    data = {x.key: x.value for x in Content.query.filter_by(page=page).all()}
    return jsonify(data)

# --- МАРШРУТЫ АДМИНКИ ---
@app.route("/admin/login", methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        u = User.query.filter_by(username=request.form['username']).first()
        if u and check_password_hash(u.password_hash, request.form['password']):
            login_user(u)
            return redirect(url_for('admin_dashboard'))
        flash('Ошибка доступа', 'error')
    return render_template("admin/login.html")

@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    return render_template("admin/dashboard.html", contents=Content.query.all())

@app.route("/admin/edit/<int:id>", methods=['GET', 'POST'])
@login_required
def edit_content(id):
    c = Content.query.get_or_404(id)
    if request.method == 'POST':
        c.value = request.form['value']
        db.session.commit()
        return redirect(url_for('admin_dashboard'))
    return render_template("admin/edit.html", content=c)

@app.route("/admin/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
