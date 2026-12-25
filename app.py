from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'military-police-secret-key-2027')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'admin_login'

# Модели базы данных
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)

class SiteContent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    page = db.Column(db.String(50), nullable=False)
    key = db.Column(db.String(100), nullable=False)
    value = db.Column(db.Text, nullable=False)
    
class AnimationSettings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    setting_name = db.Column(db.String(100), unique=True, nullable=False)
    setting_value = db.Column(db.String(200), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def init_db():
    with app.app_context():
        db.create_all()
        # Создаем админа по умолчанию если нет пользователей
        if not User.query.first():
            admin = User(
                username='admin',
                password_hash=generate_password_hash('admin123')
            )
            db.session.add(admin)
            
            # Добавляем начальный контент
            contents = [
                SiteContent(page='index', key='hero_title', value='Защита и Порядок'),
                SiteContent(page='index', key='hero_text', value='Военная полиция Вооружённых Сил Российской Федерации — специализированная структура, обеспечивающая правопорядок и законность в местах дислокации воинских частей.'),
                SiteContent(page='index', key='new_year_badge', value='🎄 С Новым 2027 Годом! 🎅'),
            ]
            for content in contents:
                db.session.add(content)
            
            # Добавляем настройки анимаций по умолчанию
            animations = [
                AnimationSettings(setting_name='snowflakes_enabled', setting_value='true'),
                AnimationSettings(setting_name='snowflakes_count', setting_value='50'),
                AnimationSettings(setting_name='lights_enabled', setting_value='true'),
                AnimationSettings(setting_name='pulse_animation', setting_value='true'),
                AnimationSettings(setting_name='fall_speed_min', setting_value='5'),
                AnimationSettings(setting_name='fall_speed_max', setting_value='10'),
            ]
            for anim in animations:
                db.session.add(anim)
            
            db.session.commit()

# Маршруты сайта
@app.route("/")
def index():
    hero_title = SiteContent.query.filter_by(page='index', key='hero_title').first()
    hero_text = SiteContent.query.filter_by(page='index', key='hero_text').first()
    new_year_badge = SiteContent.query.filter_by(page='index', key='new_year_badge').first()
    
    # Получаем настройки анимаций
    animations = {}
    for anim in AnimationSettings.query.all():
        animations[anim.setting_name] = anim.setting_value
    
    return render_template("index.html", 
                         hero_title=hero_title.value if hero_title else "Защита и Порядок",
                         hero_text=hero_text.value if hero_text else "",
                         new_year_badge=new_year_badge.value if new_year_badge else "🎄 С Новым 2027 Годом! 🎅",
                         animations=animations)

@app.route("/about")
def about():
    animations = {}
    for anim in AnimationSettings.query.all():
        animations[anim.setting_name] = anim.setting_value
    return render_template("about.html", animations=animations)

@app.route("/functions")
def functions():
    animations = {}
    for anim in AnimationSettings.query.all():
        animations[anim.setting_name] = anim.setting_value
    return render_template("functions.html", animations=animations)

@app.route("/contacts")
def contacts():
    animations = {}
    for anim in AnimationSettings.query.all():
        animations[anim.setting_name] = anim.setting_value
    return render_template("contacts.html", animations=animations)

# Админ маршруты
@app.route("/admin/login", methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash('Успешный вход!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Неверное имя пользователя или пароль', 'error')
    
    return render_template("admin/login.html")

@app.route("/admin/logout")
@login_required
def admin_logout():
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('index'))

@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    contents = SiteContent.query.all()
    animations = AnimationSettings.query.all()
    return render_template("admin/dashboard.html", contents=contents, animations=animations)

@app.route("/admin/edit/<int:id>", methods=['GET', 'POST'])
@login_required
def edit_content(id):
    content = SiteContent.query.get_or_404(id)
    
    if request.method == 'POST':
        content.value = request.form.get('value')
        db.session.commit()
        flash('Контент обновлен!', 'success')
        return redirect(url_for('admin_dashboard'))
    
    return render_template("admin/edit.html", content=content)

@app.route("/admin/animation/<int:id>", methods=['GET', 'POST'])
@login_required
def edit_animation(id):
    animation = AnimationSettings.query.get_or_404(id)
    
    if request.method == 'POST':
        animation.setting_value = request.form.get('setting_value')
        db.session.commit()
        flash('Настройки анимации обновлены!', 'success')
        return redirect(url_for('admin_dashboard'))
    
    return render_template("admin/edit_animation.html", animation=animation)

@app.route("/admin/add-content", methods=['POST'])
@login_required
def add_content():
    page = request.form.get('page')
    key = request.form.get('key')
    value = request.form.get('value')
    
    if page and key and value:
        new_content = SiteContent(page=page, key=key, value=value)
        db.session.add(new_content)
        db.session.commit()
        flash('Контент добавлен!', 'success')
    
    return redirect(url_for('admin_dashboard'))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)