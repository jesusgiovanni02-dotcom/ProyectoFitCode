from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import re
import uuid
import unicodedata
from functools import wraps
from datetime import datetime

app = Flask(__name__)

app.config['SECRET_KEY'] = 'tepalcates_clave_desarrollo_2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024

# Clave secreta para registrar cuentas con rol de administrador
CLAVE_ADMIN = 'TepalcatesAdmin2026'

app.config['UPLOAD_FOLDER'] = os.path.join(
    app.static_folder, 'uploads', 'perfiles'
)

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Inicia sesion para continuar.'

DEPORTES = [
    "Futbol",
    "Básquetbol",
    "Natación",
    "Box",
    "Gimnasia",
    "Atletismo",
    "Taekwondo",
    "Karate",
    "Tocho bandera",
    "Voleibol",
    "Cachibol",
    "Deporte adaptado",
    "Sanda",
    "Buceo",
    "Natación artística",
    "Luchas Asociadas",
    "Basquetboll En Silla De Ruedas",
    "Judo",
    "Taichi/Wushu",
    "Pelota vasca (frontón)",
    "Lima lama / Kick boxing",
    "Natación convencional",
    "Matronatación",
    "Water polo",
]


def normalizar_texto(texto):
    texto = unicodedata.normalize('NFD', texto)
    texto = ''.join(c for c in texto if unicodedata.category(c) != 'Mn')
    return texto.lower().replace('-', ' ').strip()


DEPORTES_MAP = {normalizar_texto(d): d for d in DEPORTES}

# Diccionario de modelos por deporte (una tabla separada por disciplina)
MODELOS_DEPORTES = {}


def obtener_modelo_deporte(nombre_deporte):
    clave = normalizar_texto(nombre_deporte)
    nombre_tabla = f"inscripciones_{re.sub(r'[^a-z0-9]+', '_', clave).strip('_')}"

    if nombre_tabla not in MODELOS_DEPORTES:
        nombre_clase = "Inscripcion_" + "".join(
            parte.capitalize() for parte in nombre_tabla.replace("inscripciones_", "").split("_") if parte
        )
        modelo = type(
            nombre_clase,
            (db.Model,),
            {
                "__tablename__": nombre_tabla,
                "__table_args__": {"extend_existing": True},
                "id": db.Column(db.Integer, primary_key=True),
                "usuario_id": db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False),
                "nombre": db.Column(db.String(100), nullable=False),
                "correo": db.Column(db.String(120), nullable=False),
                "edad": db.Column(db.Integer, nullable=False),
                "peso": db.Column(db.Float, nullable=False),
                "altura": db.Column(db.Float, nullable=False),
                "deporte": db.Column(db.String(50), nullable=False),
                "fecha_inscripcion": db.Column(db.DateTime, default=datetime.now, nullable=False),
            },
        )
        MODELOS_DEPORTES[nombre_tabla] = modelo

    return MODELOS_DEPORTES[nombre_tabla]


# Generar modelos para todos los deportes registrados
for deporte_item in DEPORTES:
    obtener_modelo_deporte(deporte_item)


# Modelo de usuario
class Usuario(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    correo = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

    edad = db.Column(db.Integer, nullable=False)
    peso = db.Column(db.Float, nullable=False)
    altura = db.Column(db.Float, nullable=False)

    deporte = db.Column(db.String(50), nullable=False)
    foto = db.Column(db.String(255), nullable=True)
    rol = db.Column(db.String(20), default='usuario', nullable=False)


# Modelo de comentarios
class Comentario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_nombre = db.Column(db.String(100), nullable=False)
    usuario_rol = db.Column(db.String(20), default='usuario', nullable=False)
    contenido = db.Column(db.Text, nullable=False)
    fecha = db.Column(db.DateTime, default=datetime.now, nullable=False)


@login_manager.user_loader
def cargar_usuario(user_id):
    return db.session.get(Usuario, int(user_id))


# PROTECCION PARA ADMINISTRADORES
def admin_required(func):
    @wraps(func)
    @login_required
    def decorador(*args, **kwargs):
        if current_user.rol != 'admin':
            abort(403)
        return func(*args, **kwargs)
    return decorador


# PAGINA PRINCIPAL
@app.route('/')
def inicio():
    return render_template('index.html')


# ACERCA DEL DEPORTIVO
@app.route('/acerca')
@login_required
def acerca():
    return render_template('acerca_del_deportivo.html')


# TERMINOS Y CONDICIONES
@app.route('/terminos')
def terminos():
    return render_template('terminos_y_condiciones.html')


# REGISTRO DE USUARIOS
@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if current_user.is_authenticated:
        return redirect(url_for('menu'))

    if request.method == 'POST':
        nombre = request.form['nombre'].strip()
        correo = request.form['correo'].strip().lower()
        password = request.form['password']
        confirmar = request.form['confirmar']
        edad = request.form['edad']
        peso = request.form['peso']
        altura = request.form['altura']
        deporte = request.form['deporte']
        clave_admin = request.form.get('clave_admin', '').strip()
        acepto_terminos = request.form.get('acepto_terminos')

        if not all([nombre, correo, password, edad, peso, altura, deporte]):
            flash('Completa todos los campos obligatorios.', 'error')
            return redirect(url_for('registro'))

        if not acepto_terminos:
            flash('Debes aceptar los Términos y Condiciones para registrarte.', 'error')
            return redirect(url_for('registro'))

        if len(password) < 8:
            flash('La contraseña debe tener al menos 8 caracteres.', 'error')
            return redirect(url_for('registro'))

        if password != confirmar:
            flash('Las contraseñas no coinciden.', 'error')
            return redirect(url_for('registro'))

        if deporte not in DEPORTES:
            flash('Selecciona un deporte valido.', 'error')
            return redirect(url_for('registro'))

        rol_asignado = 'usuario'
        if clave_admin:
            if clave_admin == CLAVE_ADMIN:
                rol_asignado = 'admin'
            else:
                flash('La clave de administrador es incorrecta.', 'error')
                return redirect(url_for('registro'))

        try:
            edad = int(edad)
            peso = float(peso)
            altura = float(altura)

            if not 1 <= edad <= 120 or peso <= 0 or altura <= 0:
                raise ValueError()

        except ValueError:
            flash('Verifica la edad, el peso y la altura.', 'error')
            return redirect(url_for('registro'))

        existente = Usuario.query.filter_by(correo=correo).first()

        if existente:
            flash('Este correo ya esta registrado.', 'error')
            return redirect(url_for('registro'))

        archivo = request.files.get('foto')
        nombre_foto = None

        if archivo and archivo.filename:
            extension = archivo.filename.rsplit('.', 1)[-1].lower()

            if '.' not in archivo.filename or extension not in ['jpg', 'jpeg', 'png', 'webp']:
                flash('Formato de imagen no permitido.', 'error')
                return redirect(url_for('registro'))

            nombre_foto = str(uuid.uuid4()) + '.' + extension
            archivo.save(os.path.join(app.config['UPLOAD_FOLDER'], nombre_foto))

        nuevo_usuario = Usuario(
            nombre=nombre,
            correo=correo,
            password=generate_password_hash(password),
            edad=edad,
            peso=peso,
            altura=altura,
            deporte=deporte,
            foto=nombre_foto,
            rol=rol_asignado
        )

        db.session.add(nuevo_usuario)
        db.session.commit()
        login_user(nuevo_usuario)

        flash('Registro exitoso. Bienvenido al Deportivo Tepalcates.', 'success')
        return redirect(url_for('menu'))

    return render_template('registro.html', deportes=DEPORTES)


# INICIO DE SESION
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('menu'))

    if request.method == 'POST':
        correo = request.form['correo'].strip().lower()
        password = request.form['password']

        usuario = Usuario.query.filter_by(correo=correo).first()

        if usuario and check_password_hash(usuario.password, password):
            login_user(usuario)
            flash('Bienvenido al Deportivo Tepalcates.', 'success')
            return redirect(url_for('menu'))

        flash('Correo o contraseña incorrectos.', 'error')

    return render_template('login.html')


# MENU PRINCIPAL
@app.route('/menu')
@login_required
def menu():
    return render_template('menu.html')


# CAMBIAR FOTO DE PERFIL
@app.route('/actualizar_foto', methods=['POST'])
@login_required
def actualizar_foto():
    if 'foto' not in request.files:
        flash('No seleccionaste ninguna fotografía.', 'error')
        return redirect(url_for('perfil'))

    archivo = request.files['foto']

    if archivo.filename == '':
        flash('Selecciona una fotografía.', 'error')
        return redirect(url_for('perfil'))

    extensiones = {'png', 'jpg', 'jpeg', 'webp'}
    extension = archivo.filename.rsplit('.', 1)[-1].lower()

    if '.' not in archivo.filename or extension not in extensiones:
        flash('Formato de imagen no permitido.', 'error')
        return redirect(url_for('perfil'))

    nombre_archivo = secure_filename(str(uuid.uuid4()) + '.' + extension)
    ruta = os.path.join(app.config['UPLOAD_FOLDER'], nombre_archivo)
    archivo.save(ruta)

    current_user.foto = nombre_archivo
    db.session.commit()

    flash('Tu fotografía se actualizó correctamente.', 'success')
    return redirect(url_for('perfil'))


# PERFIL DEL USUARIO
@app.route('/perfil')
@login_required
def perfil():
    deportes_inscritos = []
    inspector = db.inspect(db.engine)

    for deporte_oficial in DEPORTES:
        ModeloDeporte = obtener_modelo_deporte(deporte_oficial)
        if inspector.has_table(ModeloDeporte.__tablename__):
            registro = ModeloDeporte.query.filter_by(usuario_id=current_user.id).first()
            if registro:
                deportes_inscritos.append(deporte_oficial)

    if current_user.deporte and current_user.deporte not in deportes_inscritos:
        deportes_inscritos.insert(0, current_user.deporte)

    return render_template('perfil.html', deportes_inscritos=deportes_inscritos)


# CERRAR SESION
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Has cerrado sesion correctamente.', 'success')
    return redirect(url_for('inicio'))


# DEPORTES
@app.route('/deportes')
@login_required
def deportes():
    return render_template('deportes.html', deportes=DEPORTES)


# DETALLE DE UN DEPORTE
@app.route('/deporte/<path:nombre>')
@login_required
def detalle_deporte(nombre):
    deporte_oficial = DEPORTES_MAP.get(normalizar_texto(nombre))

    if not deporte_oficial:
        abort(404)

    ya_inscrito = False
    if current_user.is_authenticated:
        ModeloDeporte = obtener_modelo_deporte(deporte_oficial)
        ya_inscrito = ModeloDeporte.query.filter_by(usuario_id=current_user.id).first() is not None

    return render_template(
        'detalle_deportes.html',
        nombre=deporte_oficial,
        ya_inscrito=ya_inscrito
    )


# INSCRIBIRSE A UN DEPORTE (GUARDA EN LA TABLA DEL DEPORTE Y ACTUALIZA PERFIL)
@app.route('/deporte/<path:nombre>/inscribirse', methods=['POST'])
@login_required
def inscribir_deporte(nombre):
    deporte_oficial = DEPORTES_MAP.get(normalizar_texto(nombre))

    if not deporte_oficial:
        abort(404)

    ModeloDeporte = obtener_modelo_deporte(deporte_oficial)

    existente = ModeloDeporte.query.filter_by(usuario_id=current_user.id).first()
    if existente:
        current_user.deporte = deporte_oficial
        db.session.commit()
        flash(f'Ya estás inscrito en {deporte_oficial}. Se guardó en tu perfil.', 'success')
        return redirect(url_for('detalle_deporte', nombre=deporte_oficial))

    nueva_inscripcion = ModeloDeporte(
        usuario_id=current_user.id,
        nombre=current_user.nombre,
        correo=current_user.correo,
        edad=current_user.edad,
        peso=current_user.peso,
        altura=current_user.altura,
        deporte=deporte_oficial
    )

    current_user.deporte = deporte_oficial

    db.session.add(nueva_inscripcion)
    db.session.commit()

    flash(f'¡Te has inscrito en {deporte_oficial} y se guardó en tu perfil!', 'success')
    return redirect(url_for('detalle_deporte', nombre=deporte_oficial))


# CANCELAR O BORRAR SUSCRIPCION A UN DEPORTE
@app.route('/deporte/<path:nombre>/cancelar', methods=['POST'])
@login_required
def cancelar_inscripcion(nombre):
    deporte_oficial = DEPORTES_MAP.get(normalizar_texto(nombre))

    if not deporte_oficial:
        abort(404)

    ModeloDeporte = obtener_modelo_deporte(deporte_oficial)
    inscripcion = ModeloDeporte.query.filter_by(usuario_id=current_user.id).first()

    if not inscripcion:
        flash(f'No estás inscrito en {deporte_oficial}.', 'error')
        return redirect(url_for('detalle_deporte', nombre=deporte_oficial))

    db.session.delete(inscripcion)

    if current_user.deporte == deporte_oficial:
        siguiente_deporte = None
        inspector = db.inspect(db.engine)
        for deporte_item in DEPORTES:
            ModeloOtro = obtener_modelo_deporte(deporte_item)
            if inspector.has_table(ModeloOtro.__tablename__):
                otro_registro = ModeloOtro.query.filter_by(usuario_id=current_user.id).first()
                if otro_registro:
                    siguiente_deporte = deporte_item
                    break
        current_user.deporte = siguiente_deporte or 'Sin asignar'

    db.session.commit()

    flash(f'Has cancelado tu suscripción a {deporte_oficial}.', 'success')
    return redirect(url_for('detalle_deporte', nombre=deporte_oficial))


# VER INSCRITOS POR DEPORTE (SOLO ADMIN)
@app.route('/admin/inscripciones/<path:nombre>')
@admin_required
def ver_inscripciones_deporte(nombre):
    deporte_oficial = DEPORTES_MAP.get(normalizar_texto(nombre))

    if not deporte_oficial:
        abort(404)

    ModeloDeporte = obtener_modelo_deporte(deporte_oficial)
    inscritos = ModeloDeporte.query.order_by(ModeloDeporte.fecha_inscripcion.desc()).all()

    return render_template(
        'inscripciones_deporte.html',
        nombre=deporte_oficial,
        inscritos=inscritos,
        deportes=DEPORTES
    )


# PANEL DE ADMINISTRACION
@app.route('/admin/usuarios')
@admin_required
def usuarios():
    lista_usuarios = Usuario.query.order_by(Usuario.nombre).all()
    return render_template('usuarios.html', usuarios=lista_usuarios)


# CREAR USUARIO O ADMINISTRADOR (DESDE PANEL ADMIN)
@app.route('/admin/crear_usuario', methods=['GET', 'POST'])
@admin_required
def admin_crear_usuario():
    if request.method == 'POST':
        nombre = request.form['nombre'].strip()
        correo = request.form['correo'].strip().lower()
        password = request.form['password']
        confirmar = request.form['confirmar']
        edad = request.form['edad']
        peso = request.form['peso']
        altura = request.form['altura']
        deporte = request.form['deporte']
        rol = request.form.get('rol', 'usuario')

        if not all([nombre, correo, password, edad, peso, altura, deporte]):
            flash('Completa todos los campos obligatorios.', 'error')
            return redirect(url_for('admin_crear_usuario'))

        if len(password) < 8:
            flash('La contraseña debe tener al menos 8 caracteres.', 'error')
            return redirect(url_for('admin_crear_usuario'))

        if password != confirmar:
            flash('Las contraseñas no coinciden.', 'error')
            return redirect(url_for('admin_crear_usuario'))

        if deporte not in DEPORTES:
            flash('Selecciona un deporte valido.', 'error')
            return redirect(url_for('admin_crear_usuario'))

        if rol not in ['usuario', 'admin']:
            flash('Selecciona un rol valido.', 'error')
            return redirect(url_for('admin_crear_usuario'))

        try:
            edad = int(edad)
            peso = float(peso)
            altura = float(altura)

            if not 1 <= edad <= 120 or peso <= 0 or altura <= 0:
                raise ValueError()
        except ValueError:
            flash('Verifica la edad, el peso y la altura.', 'error')
            return redirect(url_for('admin_crear_usuario'))

        if Usuario.query.filter_by(correo=correo).first():
            flash('Este correo ya esta registrado.', 'error')
            return redirect(url_for('admin_crear_usuario'))

        archivo = request.files.get('foto')
        nombre_foto = None

        if archivo and archivo.filename:
            extension = archivo.filename.rsplit('.', 1)[-1].lower()
            if '.' not in archivo.filename or extension not in ['jpg', 'jpeg', 'png', 'webp']:
                flash('Formato de imagen no permitido.', 'error')
                return redirect(url_for('admin_crear_usuario'))

            nombre_foto = str(uuid.uuid4()) + '.' + extension
            archivo.save(os.path.join(app.config['UPLOAD_FOLDER'], nombre_foto))

        nuevo = Usuario(
            nombre=nombre,
            correo=correo,
            password=generate_password_hash(password),
            edad=edad,
            peso=peso,
            altura=altura,
            deporte=deporte,
            foto=nombre_foto,
            rol=rol
        )

        db.session.add(nuevo)
        db.session.commit()

        flash(f'Cuenta de {rol} creada exitosamente para {nombre}.', 'success')
        return redirect(url_for('usuarios'))

    return render_template('admin_crear_usuario.html', deportes=DEPORTES)


# CONSULTAR PERFIL DE UN USUARIO
@app.route('/admin/usuario/<int:user_id>')
@admin_required
def ver_usuario(user_id):
    usuario = db.session.get(Usuario, user_id)

    if usuario is None:
        abort(404)

    return render_template('admin_usuario.html', usuario=usuario)


# COMENTARIOS
@app.route('/comentarios', methods=['GET', 'POST'])
@login_required
def comentarios():
    if request.method == 'POST':
        texto = request.form.get('contenido', '').strip()

        if not texto:
            flash('El comentario no puede estar vacío.', 'error')
            return redirect(url_for('comentarios'))

        nuevo_comentario = Comentario(
            usuario_nombre=current_user.nombre,
            usuario_rol=current_user.rol,
            contenido=texto
        )

        db.session.add(nuevo_comentario)
        db.session.commit()

        flash('Comentario publicado correctamente.', 'success')
        return redirect(url_for('comentarios'))

    lista_comentarios = Comentario.query.order_by(Comentario.fecha.desc()).all()
    return render_template('comentarios.html', comentarios=lista_comentarios)


# ELIMINAR COMENTARIO (SOLO ADMIN)
@app.route('/eliminar_comentario/<int:id>', methods=['POST'])
@admin_required
def eliminar_comentario(id):
    comentario = db.session.get(Comentario, id)

    if comentario is None:
        abort(404)

    db.session.delete(comentario)
    db.session.commit()

    flash('Comentario eliminado correctamente.', 'success')
    return redirect(url_for('comentarios'))


# PREVENCION DE ADICCIONES
@app.route('/prevencion')
@login_required
def prevencion():
    return render_template('prevencion.html')


# CONTACTO
@app.route('/contacto')
@login_required
def contacto():
    return render_template('contacto.html')


# CREAR BASE DE DATOS
with app.app_context():
    db.create_all()

    columnas = [
        columna['name']
        for columna in db.inspect(db.engine).get_columns('usuario')
    ]

    if 'rol' not in columnas:
        with db.engine.begin() as conexion:
            conexion.execute(db.text("""
                ALTER TABLE usuario
                ADD COLUMN rol VARCHAR(20)
                NOT NULL DEFAULT 'usuario'
            """))

if __name__ == '__main__':
    app.run(debug=True)