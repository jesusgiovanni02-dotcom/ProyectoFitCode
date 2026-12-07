from app import app, db, Usuario

with app.app_context():

    correo_admin = "afre1308@gmail.com"

    usuario = Usuario.query.filter_by(
        correo=correo_admin
    ).first()

    if usuario:
        usuario.rol = "admin"
        db.session.commit()

        print("Cuenta convertida en administrador.")

    else:
        print("Primero registra esa cuenta.")
