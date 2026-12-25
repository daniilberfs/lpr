import os
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# Настройки
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'super-secret-key')
basedir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(basedir, 'instance', 'site.db')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'admin_login'

# Модели
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)

class SiteContent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    section = db.Column(db.String(50), nullable=False)
    key = db.Column(db.String(100), nullable=False)
    value = db.Column(db.Text, nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Инициализация БД
def init_db():
    try:
        with app.app_context():
            os.makedirs(os.path.join(basedir, 'instance'), exist_ok=True)
            db.create_all()
            
            if not User.query.first():
                admin = User(username='admin', password_hash=generate_password_hash('admin123'))
                db.session.add(admin)
                
                # Добавляем контент только если его нет
                if not SiteContent.query.first():
                    data = [
                        ('hero', 'title', 'Порядок.\nДисциплина.\nЧесть.'),
                        ('hero', 'desc', 'Мы обеспечиваем законность там, где другие бессильны.'),
                        ('stats', 's1_num', '24/7'), ('stats', 's1_lbl', 'Несение службы'),
                        ('stats', 's2_num', '150+'), ('stats', 's2_lbl', 'Сотрудников'),
                        ('cta', 'title', 'Готов встать в строй?'),
                        ('cta', 'desc', 'Заполни анкету в Discord.')
                    ]
                    for s, k, v in data:
                        db.session.add(SiteContent(section=s, key=k, value=v))
                
                db.session.commit()
                print("✅ DB Initialized")
    except Exception as e:
        print(f"❌ DB Error: {e}")

# Запускаем инициализацию при старте
init_db()

# Маршруты
@app.route("/")
def index():
    hero = {c.key: c.value for c in SiteContent.query.filter_by(section='hero').all()}
    stats_raw = {c.key: c.value for c in SiteContent.query.filter_by(section='stats').all()}
    cta = {c.key: c.value for c in SiteContent.query.filter_by(section='cta').all()}
    
    # Формируем список статистики
    stats = []
    for i in range(1, 5):
        n = stats_raw.get(f's{i}_num', '')
        l = stats_raw.get(f's{i}_lbl', '')
        if n: stats.append({'num': n, 'label': l})
        
    return render_template("index.html", hero=hero, stats=stats, cta=cta)

@app.route("/admin/login", methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        u = User.query.filter_by(username=request.form['username']).first()
        if u and check_password_hash(u.password_hash, request.form['password']):
            login_user(u)
            return redirect(url_for('admin_dashboard'))
        flash('Ошибка входа', 'error')
    return render_template("admin/login.html")

@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    return render_template("admin/dashboard.html", contents=SiteContent.query.all())

@app.route("/admin/edit/<int:id>", methods=['GET', 'POST'])
@login_required
def edit_content(id):
    c = SiteContent.query.get_or_404(id)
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
