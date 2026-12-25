import os
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'rp-secret-key-2024')
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'instance', 'rp_site.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'admin_login'

# --- МОДЕЛИ БАЗЫ ДАННЫХ ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)

class SiteContent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    section = db.Column(db.String(50), nullable=False) # hero, stats, departments
    key = db.Column(db.String(100), nullable=False)
    value = db.Column(db.Text, nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def init_db():
    with app.app_context():
        os.makedirs(os.path.join(basedir, 'instance'), exist_ok=True)
        db.create_all()
        
        if not User.query.first():
            admin = User(username='admin', password_hash=generate_password_hash('admin123'))
            db.session.add(admin)
            
            # Начальный контент в стиле RP
            defaults = [
                ('hero', 'title', 'Порядок.\nДисциплина.\nЧесть.'),
                ('hero', 'desc', 'Мы обеспечиваем законность там, где другие бессильны. Патруль, дознание и спецоперации — элита военной полиции.'),
                ('stats', 'stat1_num', '24/7'), ('stats', 'stat1_label', 'Несение службы'),
                ('stats', 'stat2_num', '150+'), ('stats', 'stat2_label', 'Сотрудников'),
                ('stats', 'stat3_num', '98%'), ('stats', 'stat3_label', 'Раскрываемость'),
                ('stats', 'stat4_num', 'RP'), ('stats', 'stat4_label', 'Высокий уровень'),
                ('cta', 'title', 'Готов встать в строй?'),
                ('cta', 'desc', 'Заполни анкету в Discord. Офицеры отдела кадров рассмотрят твою кандидатуру в течение 24 часов.')
            ]
            for sec, k, v in defaults:
                if not SiteContent.query.filter_by(section=sec, key=k).first():
                    db.session.add(SiteContent(section=sec, key=k, value=v))
            
            db.session.commit()
            print("✅ База данных инициализирована")

try:
    init_db()
except Exception as e:
    print(f"⚠️ Ошибка инициализации БД: {e}")

# --- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ---
def get_content(section):
    data = {}
    for item in SiteContent.query.filter_by(section=section).all():
        data[item.key] = item.value
    return data

# --- МАРШРУТЫ САЙТА ---
@app.route("/")
def index():
    hero = get_content('hero')
    stats = get_content('stats')
    cta = get_content('cta')
    
    # Преобразуем плоский dict статистики в список для шаблона
    stats_list = []
    for i in range(1, 5):
        num = stats.get(f'stat{i}_num', '')
        label = stats.get(f'stat{i}_label', '')
        if num or label:
            stats_list.append({'num': num, 'label': label})
            
    return render_template("index.html", hero=hero, stats=stats_list, cta=cta)

# --- МАРШРУТЫ АДМИНКИ ---
@app.route("/admin/login", methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and check_password_hash(user.password_hash, request.form['password']):
            login_user(user)
            flash('Добро пожаловать, офицер!', 'success')
            return redirect(url_for('admin_dashboard'))
        flash('Неверные учетные данные', 'error')
    return render_template("admin/login.html")

@app.route("/admin/logout")
@login_required
def admin_logout():
    logout_user()
    return redirect(url_for('index'))

@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    contents = SiteContent.query.all()
    return render_template("admin/dashboard.html", contents=contents)

@app.route("/admin/edit/<int:id>", methods=['GET', 'POST'])
@login_required
def edit_content(id):
    content = SiteContent.query.get_or_404(id)
    if request.method == 'POST':
        content.value = request.form['value']
        db.session.commit()
        flash('Изменения сохранены', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template("admin/edit.html", content=content)

if __name__ == "__main__":
    app.run(debug=True)
