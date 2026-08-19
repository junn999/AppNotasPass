from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__)

# Configuración: Usa variables de entorno en Render, o SQLite en local
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'mi_clave_secreta_local')
uri = os.getenv("DATABASE_URL", "sqlite:///notas_locales.db")
if uri.startswith("postgres://"):
    uri = uri.replace("postgres://", "postgresql://", 1)

app.config['SQLALCHEMY_DATABASE_URI'] = uri
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# --- MODELOS DE BASE DE DATOS ---
class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    notas = db.relationship('Nota', backref='autor', lazy=True)

class Nota(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(100), nullable=False)
    contenido = db.Column(db.Text, nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'), nullable=False)

# Crear tablas
with app.app_context():
    db.create_all()

# --- RUTAS DE AUTENTICACIÓN ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        # Verificar si el usuario ya existe
        if Usuario.query.filter_by(username=username).first():
            return "El usuario ya existe. Intenta con otro."
            
        hashed_pw = generate_password_hash(password)
        nuevo_user = Usuario(username=username, password=hashed_pw)
        db.session.add(nuevo_user)
        db.session.commit()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = Usuario.query.filter_by(username=request.form['username']).first()
        if user and check_password_hash(user.password, request.form['password']):
            session['user_id'] = user.id
            return redirect(url_for('index'))
        return "Credenciales incorrectas."
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('login'))

# --- RUTAS CRUD DE NOTAS ---
@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    # READ: Mostrar notas del usuario actual
    mis_notas = Nota.query.filter_by(usuario_id=session['user_id']).all()
    return render_template('index.html', notas=mis_notas)

@app.route('/create', methods=['POST'])
def create():
    if 'user_id' in session:
        nueva_nota = Nota(
            titulo=request.form['titulo'],
            contenido=request.form['contenido'],
            usuario_id=session['user_id']
        )
        db.session.add(nueva_nota)
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/update/<int:id>', methods=['GET', 'POST'])
def update(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    nota = Nota.query.get_or_404(id)
    if nota.usuario_id != session['user_id']:
        return "Acceso denegado."

    if request.method == 'POST':
        nota.titulo = request.form['titulo']
        nota.contenido = request.form['contenido']
        db.session.commit()
        return redirect(url_for('index'))
        
    return render_template('update.html', nota=nota)

@app.route('/delete/<int:id>')
def delete(id):
    if 'user_id' in session:
        nota = Nota.query.get(id)
        if nota and nota.usuario_id == session['user_id']:
            db.session.delete(nota)
            db.session.commit()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)