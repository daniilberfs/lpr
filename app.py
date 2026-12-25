import os, json
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'premium-mp-secret')

basedir = os.path.abspath(os.path.dirname(__file__))
db_dir = os.path.join(basedir, 'instance')
os.makedirs(db_dir, exist_ok=True)
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(db_dir, "site.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'admin_login'

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)

class Content(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    page = db.Column(db.String(50), nullable=False)
    key = db.Column(db.String(100), nullable=False)
    value = db.Column(db.Text, nullable=False)
    sort_order = db.Column(db.Integer, default=0) # Для порядка карточек

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def init_db():
    with app.app_context():
        db.create_all()
        if not User.query.first():
            db.session.add(User(username='admin', password_hash=generate_password_hash('admin123')))
            
            # Начальный контент
            defaults = [
                ('index', 'hero_title', 'ВОЕННАЯ ПОЛИЦИЯ'),
                ('index', 'hero_sub', 'Гарант законности и порядка в Вооруженных Силах.'),
                ('index', 'stat_1_val', '24/7'), ('index', 'stat_1_lbl', 'РЕЖИМ СЛУЖБЫ'),
                ('index', 'stat_2_val', '150+'), ('index', 'stat_2_lbl', 'СОТРУДНИКОВ'),
                ('index', 'stat_3_val', '98%'), ('index', 'stat_3_lbl', 'РАСКРЫТИЕ'),
                ('about', 'title', 'О СТРУКТУРЕ'),
                ('about', 'text', 'Военная полиция обеспечивает поддержание уставного порядка, регулирование движения транспорта и охрану объектов.'),
                ('units', 'title', 'ПОДРАЗДЕЛЕНИЯ'),
                # Динамические карточки (sort_order важен!)
                ('units_card', 'card_1_title', 'ПАТРУЛЬНАЯ СЛУЖБА', 1),
                ('units_card', 'card_1_desc', 'Контроль порядка, проверка документов, конвоирование.', 1),
                ('units_card', 'card_2_title', 'УГОЛОВНЫЙ РОЗЫСК', 2),
                ('units_card', 'card_2_desc', 'Раскрытие преступлений, оперативная работа.', 2),
                ('units_card', 'card_3_title', 'СПЕЦИАЛЬНЫЙ ОТРЯД', 3),
                ('units_card', 'card_3_desc', 'Штурмовые операции, освобождение заложников.', 3),
                ('join', 'title', 'СЛУЖБА ПО КОНТРАКТУ'),
                ('join', 'desc', 'Станьте частью элиты. Стабильность, льготы, карьера.'),
                ('global', 'footer_text', '© 2027 MILITARY POLICE. OFFICIAL SITE.')
            ]
            for item in defaults:
                if len(item) == 3: p, k, v = item; s = 0
                else: p, k, v, s = item
                
                if not Content.query.filter_by(page=p, key=k).first():
                    db.session.add(Content(page=p, key=k, value=v, sort_order=s))
            db.session.commit()

init_db()

# Маршруты
@app.route("/")
def index():
    c = {x.key: x.value for x in Content.query.filter_by(page='index').all()}
    stats = []
    for i in range(1, 4):
        v = c.get(f'stat_{i}_val', '')
        l = c.get(f'stat_{i}_lbl', '')
        if v: stats.append({'val': v, 'lbl': l})
    return render_template("index.html", hero_title=c.get('hero_title',''), hero_sub=c.get('hero_sub',''), stats=stats)

@app.route("/about")
def about():
    c = {x.key: x.value for x in Content.query.filter_by(page='about').all()}
    return render_template("about.html", title=c.get('title',''), text=c.get('text',''))

@app.route("/units")
def units():
    c = {x.key: x.value for x in Content.query.filter_by(page='units').all()}
    cards = Content.query.filter_by(page='units_card').order_by(Content.sort_order).all()
    return render_template("units.html", title=c.get('title',''), cards=cards)

@app.route("/join")
def join():
    c = {x.key: x.value for x in Content.query.filter_by(page='join').all()}
    return render_template("join.html", title=c.get('title',''), desc=c.get('desc',''))

@app.route("/api/content/<page>")
def api_content(page):
    if page == 'units':
        cards = Content.query.filter_by(page='units_card').order_by(Content.sort_order).all()
        data = {'title': '', 'cards': [{'id':c.id, 'title':c.value if 'title' in c.key else '', 'desc': c.value if 'desc' in c.key else ''} for c in cards]} 
        # Упрощенный API для единиц, лучше переделать под нормальный JSON, но для SPA хватит
    data = {x.key: x.value for x in Content.query.filter_by(page=page).all()}
    return jsonify(data)

# Админка
@app.route("/admin/login", methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        u = User.query.filter_by(username=request.form['username']).first()
        if u and check_password_hash(u.password_hash, request.form['password']):
            login_user(u); return redirect(url_for('admin_dashboard'))
        flash('Ошибка', 'error')
    return render_template("admin/login.html")

@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    contents = Content.query.order_by(Content.page, Content.sort_order).all()
    return render_template("admin/dashboard.html", contents=contents)

@app.route("/admin/edit/<int:id>", methods=['GET', 'POST'])
@login_required
def edit_content(id):
    c = Content.query.get_or_404(id)
    if request.method == 'POST':
        c.value = request.form['value']
        if 'sort_order' in request.form:
            try: c.sort_order = int(request.form['sort_order'])
            except: pass
        db.session.commit(); return redirect(url_for('admin_dashboard'))
    return render_template("admin/edit.html", content=c)

@app.route("/admin/add-card", methods=['POST'])
@login_required
def add_card():
    title = request.form.get('title')
    desc = request.form.get('desc')
    order = request.form.get('order', 99)
    if title and desc:
        max_id = Content.query.filter_by(page='units_card').count() + 1
        db.session.add(Content(page='units_card', key=f'card_{max_id}_title', value=title, sort_order=int(order)))
        db.session.add(Content(page='units_card', key=f'card_{max_id}_desc', value=desc, sort_order=int(order)))
        db.session.commit()
    return redirect(url_for('admin_dashboard'))

@app.route("/admin/logout")
@login_required
def logout():
    logout_user(); return redirect(url_for('index'))

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
