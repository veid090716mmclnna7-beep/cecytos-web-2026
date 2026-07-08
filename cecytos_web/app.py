from flask import Flask, render_template, request, redirect, url_for, flash, session
import mysql.connector
from datetime import date

# Inicializar aplicación
app = Flask(__name__)
app.secret_key = "clave_secreta_segura_2026_ceytos_admin_v2"
CLAVE_ADMIN = "CECYTOS_WEB_SERVICE_2026"  # Clave para designar administradores


def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="admin",
        database="servicios_locales",
        charset="utf8mb4"
    )


def solo_admin():
    if 'usuario_id' not in session or session.get('rol') != 'admin':
        flash("⚠️ Acceso restringido: solo administradores pueden ingresar aquí")
        return redirect(url_for('Panel'))
    return None


@app.route('/')
def Inicio():
    return render_template('index.html')

@app.route('/Sesion')
def Sesion():
    return render_template('sesion.html')

@app.route('/Registro')
def Registro():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id_delegacion, nombre FROM delegaciones ORDER BY nombre")
    delegaciones = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('registro.html', delegaciones=delegaciones)

@app.route('/Ayuda')
def Ayuda():
    return render_template('ayuda.html')

@app.route('/Panel')
def Panel():
    if 'usuario_id' not in session:
        flash("⚠️ Debes iniciar sesión primero")
        return redirect(url_for('Sesion'))
    
    if session.get('rol') == 'admin':
        return render_template('panel_admin.html', usuario=session)
    elif session.get('tipo') == 'ciudadano':
        return render_template('panel_ciudadano.html', usuario=session)
    elif session.get('tipo') == 'empleado':
        return render_template('panel_empleado.html', usuario=session)
    else:
        flash("❌ Tipo de usuario no reconocido")
        session.clear()
        return redirect(url_for('Sesion'))

@app.route('/Configuracion')
def Configuracion():
    if 'usuario_id' not in session:
        flash("⚠️ Debes iniciar sesión primero")
        return redirect(url_for('Sesion'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT nombre, email, id_delegacion FROM usuarios WHERE id_usuario = %s", (session['usuario_id'],))
    usuario = cursor.fetchone()
    cursor.execute("SELECT id_delegacion, nombre FROM delegaciones ORDER BY nombre")
    delegaciones = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('configuracion.html', usuario=usuario, delegaciones=delegaciones)

@app.route('/guardar_configuracion', methods=['POST'])
def guardar_configuracion():
    if 'usuario_id' not in session:
        flash("⚠️ Sesión no iniciada")
        return redirect(url_for('Sesion'))

    nuevo_nombre = request.form['nombre'].strip()
    nuevo_email = request.form['email'].strip().lower()
    nueva_contraseña = request.form.get('password', '').strip()
    confirmar_contraseña = request.form.get('confirmar_password', '').strip()
    nueva_delegacion = request.form.get('id_delegacion', '').strip()

    if not nuevo_nombre or not nuevo_email or not nueva_delegacion:
        flash("❌ Nombre, correo y delegación son obligatorios")
        return redirect(url_for('Configuracion'))

    if nueva_contraseña:
        if nueva_contraseña != confirmar_contraseña:
            flash("❌ Las contraseñas no coinciden")
            return redirect(url_for('Configuracion'))
        if len(nueva_contraseña) < 4:
            flash("❌ La contraseña debe tener al menos 4 caracteres")
            return redirect(url_for('Configuracion'))

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        if nueva_contraseña:
            sql = """UPDATE usuarios 
                     SET nombre = %s, email = %s, contraseña = %s, id_delegacion = %s 
                     WHERE id_usuario = %s"""
            valores = (nuevo_nombre, nuevo_email, nueva_contraseña, nueva_delegacion, session['usuario_id'])
        else:
            sql = """UPDATE usuarios 
                     SET nombre = %s, email = %s, id_delegacion = %s 
                     WHERE id_usuario = %s"""
            valores = (nuevo_nombre, nuevo_email, nueva_delegacion, session['usuario_id'])

        cursor.execute(sql, valores)
        conn.commit()

        session['nombre'] = nuevo_nombre
        session['id_delegacion'] = nueva_delegacion
        flash("✅ Datos actualizados correctamente")

    except mysql.connector.Error as e:
        if "Duplicate entry" in str(e):
            flash("❌ Ese correo ya está registrado en otra cuenta")
        else:
            flash(f"❌ Error: {str(e)}")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('Configuracion'))


@app.route('/Tramites')
def Tramites():
    if 'usuario_id' not in session or session.get('tipo') != 'ciudadano':
        flash("⚠️ Acceso permitido solo para ciudadanos")
        return redirect(url_for('Sesion'))
    return render_template('tramites.html')

@app.route('/iniciar_tramite', methods=['POST'])
def iniciar_tramite():
    if 'usuario_id' not in session or session.get('tipo') != 'ciudadano':
        flash("⚠️ Acceso solo para usuarios ciudadanos")
        return redirect(url_for('Sesion'))
    
    opcion = request.form.get('tramite_id')
    if opcion == '1':
        return redirect(url_for('NuevaSolicitud'))
    elif opcion == '2':
        return redirect(url_for('MisSolicitudes'))
    elif opcion == '3':
        return redirect(url_for('Consultas'))
    else:
        flash("❌ Opción no válida")
        return redirect(url_for('Panel'))

@app.route('/Consultas')
def Consultas():
    if 'usuario_id' not in session or session.get('tipo') != 'ciudadano':
        flash("⚠️ No tienes permiso para ver esta sección")
        return redirect(url_for('Panel'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT nombre, categoria, disponibilidad, contacto FROM servicios ORDER BY nombre")
    servicios = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('consultas.html', servicios=servicios)

@app.route('/NuevaSolicitud')
def NuevaSolicitud():
    if 'usuario_id' not in session or session.get('tipo') != 'ciudadano':
        flash("⚠️ No tienes permiso para ver esta sección")
        return redirect(url_for('Panel'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id_servicio, nombre, categoria, disponibilidad FROM servicios ORDER BY nombre")
    servicios = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('tramite_nueva.html', servicios=servicios)

@app.route('/guardar_solicitud', methods=['POST'])
def guardar_solicitud():
    if 'usuario_id' not in session or session.get('tipo') != 'ciudadano':
        return redirect(url_for('Sesion'))
    id_servicio = request.form['id_servicio']
    comentarios = request.form['comentarios'].strip()
    fecha = date.today()
    estado = "Pendiente"

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT disponibilidad FROM servicios WHERE id_servicio = %s", (id_servicio,))
        servicio = cursor.fetchone()
        if not servicio:
            flash("❌ El servicio seleccionado no existe")
            return redirect(url_for('NuevaSolicitud'))
        if servicio['disponibilidad'] == "Ocupado":
            flash("❌ Lo sentimos, el servicio está ocupado por el momento.")
            return redirect(url_for('NuevaSolicitud'))

        sql = """INSERT INTO solicitudes (fecha, estado, comentarios, id_usuario, id_servicio)
                 VALUES (%s, %s, %s, %s, %s)"""
        cursor.execute(sql, (fecha, estado, comentarios, session['usuario_id'], id_servicio))
        conn.commit()
        flash("✅ Solicitud enviada correctamente")
    except Exception as e:
        flash(f"❌ Error: {str(e)}")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('MisSolicitudes'))

@app.route('/MisSolicitudes')
def MisSolicitudes():
    if 'usuario_id' not in session or session.get('tipo') != 'ciudadano':
        return redirect(url_for('Sesion'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    sql = """SELECT s.id_solicitud, s.fecha, s.estado, s.comentarios, sv.nombre AS servicio
             FROM solicitudes s JOIN servicios sv ON s.id_servicio = sv.id_servicio
             WHERE s.id_usuario = %s ORDER BY s.fecha DESC"""
    cursor.execute(sql, (session['usuario_id'],))
    solicitudes = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('tramite_estatus.html', solicitudes=solicitudes)

@app.route('/RegistrarServicio')
def RegistrarServicio():
    if 'usuario_id' not in session or session.get('tipo') != 'empleado':
        flash("⚠️ No tienes permiso para registrar servicios")
        return redirect(url_for('Panel'))
    return render_template('registrar_servicio.html')

@app.route('/procesar_registro_servicio', methods=['POST'])
def procesar_registro_servicio():
    if 'usuario_id' not in session or session.get('tipo') != 'empleado':
        return redirect(url_for('Sesion'))
    nombre_servicio = request.form['nombre_servicio'].strip()
    categoria = request.form['categoria'].strip()
    disponibilidad = request.form['disponibilidad'].strip()
    contacto = request.form['contacto'].strip()

    if not nombre_servicio or not categoria or not disponibilidad or not contacto:
        flash("❌ Todos los campos son obligatorios")
        return redirect(url_for('RegistrarServicio'))

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        sql = """INSERT INTO servicios (nombre, categoria, disponibilidad, id_usuario, contacto)
                 VALUES (%s, %s, %s, %s, %s)"""
        cursor.execute(sql, (nombre_servicio, categoria, disponibilidad, session['usuario_id'], contacto))
        conn.commit()
        flash("✅ Servicio registrado exitosamente")
    except Exception as e:
        flash(f"❌ Error: {str(e)}")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('MisServicios'))

@app.route('/MisServicios')
def MisServicios():
    if 'usuario_id' not in session or session.get('tipo') != 'empleado':
        return redirect(url_for('Sesion'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id_servicio, nombre, categoria, disponibilidad, contacto FROM servicios WHERE id_usuario = %s", (session['usuario_id'],))
    mis_servicios = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('mis_servicios.html', servicios=mis_servicios)

@app.route('/EditarServicio/<int:id_servicio>')
def EditarServicio(id_servicio):
    if 'usuario_id' not in session or session.get('tipo') != 'empleado':
        return redirect(url_for('Sesion'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM servicios WHERE id_servicio = %s AND id_usuario = %s", (id_servicio, session['usuario_id']))
    servicio = cursor.fetchone()
    cursor.close()
    conn.close()
    if not servicio:
        flash("❌ No tienes permiso para modificar este servicio")
        return redirect(url_for('MisServicios'))
    return render_template('editar_servicio.html', servicio=servicio)

@app.route('/procesar_edicion_servicio/<int:id_servicio>', methods=['POST'])
def procesar_edicion_servicio(id_servicio):
    if 'usuario_id' not in session or session.get('tipo') != 'empleado':
        return redirect(url_for('Sesion'))
    nombre = request.form['nombre_servicio'].strip()
    categoria = request.form['categoria'].strip()
    disponibilidad = request.form['disponibilidad'].strip()
    contacto = request.form['contacto'].strip()

    if not nombre or not categoria or not disponibilidad or not contacto:
        flash("❌ Todos los campos son obligatorios")
        return redirect(url_for('EditarServicio', id_servicio=id_servicio))

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        sql = """UPDATE servicios SET nombre = %s, categoria = %s, disponibilidad = %s, contacto = %s
                 WHERE id_servicio = %s AND id_usuario = %s"""
        cursor.execute(sql, (nombre, categoria, disponibilidad, contacto, id_servicio, session['usuario_id']))
        conn.commit()
        flash("✅ Servicio actualizado correctamente")
    except Exception as e:
        flash(f"❌ Error: {str(e)}")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('MisServicios'))

@app.route('/SolicitudesRecibidas')
def SolicitudesRecibidas():
    if 'usuario_id' not in session or session.get('tipo') != 'empleado':
        return redirect(url_for('Sesion'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    sql = """SELECT s.id_solicitud, s.fecha, s.estado, s.comentarios,
                    u.nombre AS usuario, sv.nombre AS servicio
             FROM solicitudes s
             JOIN servicios sv ON s.id_servicio = sv.id_servicio
             JOIN usuarios u ON s.id_usuario = u.id_usuario
             WHERE sv.id_usuario = %s
             ORDER BY s.fecha DESC"""
    cursor.execute(sql, (session['usuario_id'],))
    solicitudes = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('solicitudes_recibidas.html', solicitudes=solicitudes)

@app.route('/cambiar_estado_solicitud/<int:id_solicitud>', methods=['POST'])
def cambiar_estado_solicitud(id_solicitud):
    if 'usuario_id' not in session or session.get('tipo') != 'empleado':
        return redirect(url_for('Sesion'))
    nuevo_estado = request.form['estado']
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""SELECT s.id_servicio FROM solicitudes s
                          JOIN servicios sv ON s.id_servicio = sv.id_servicio
                          WHERE s.id_solicitud = %s AND sv.id_usuario = %s""",
                          (id_solicitud, session['usuario_id']))
        if not cursor.fetchone():
            flash("❌ No puedes modificar esta solicitud")
            return redirect(url_for('SolicitudesRecibidas'))
        
        cursor.execute("UPDATE solicitudes SET estado = %s WHERE id_solicitud = %s", (nuevo_estado, id_solicitud))
        conn.commit()
        flash("✅ Estado actualizado correctamente")
    except Exception as e:
        flash(f"❌ Error: {str(e)}")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('SolicitudesRecibidas'))

@app.route('/procesar_login', methods=['POST'])
def procesar_login():
    usuario = request.form['usuario'].strip()
    contraseña = request.form['contraseña'].strip()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    sql = """SELECT id_usuario, nombre, email, rol, tipo, id_delegacion
             FROM usuarios WHERE (nombre = %s OR email = %s) AND contraseña = %s"""
    cursor.execute(sql, (usuario, usuario, contraseña))
    datos = cursor.fetchone()
    cursor.close()
    conn.close()
    if datos:
        session['usuario_id'] = datos['id_usuario']
        session['nombre'] = datos['nombre']
        session['rol'] = datos['rol']
        session['tipo'] = datos['tipo']
        session['id_delegacion'] = datos['id_delegacion']
        flash(f"✅ Bienvenido, {datos['nombre']}")
        return redirect(url_for('Panel'))
    else:
        flash("❌ Usuario o contraseña incorrectos")
        return redirect(url_for('Sesion'))

@app.route('/procesar_registro', methods=['POST'])
def procesar_registro():
    nombre = request.form['nombre'].strip()
    email = request.form['email'].strip().lower()
    contraseña = request.form['password'].strip()
    id_delegacion = request.form['id_delegacion'].strip()
    tipo_usuario = request.form['tipo_usuario'].strip()

    if not nombre or not email or not contraseña or not id_delegacion or not tipo_usuario:
        flash("❌ Todos los campos son obligatorios")
        return redirect(url_for('Registro'))

    if tipo_usuario not in ['ciudadano', 'empleado']:
        flash("❌ Tipo de usuario no válido")
        return redirect(url_for('Registro'))

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT id_usuario FROM usuarios WHERE email = %s", (email,))
        if cursor.fetchone():
            flash("❌ Este correo ya está registrado")
            cursor.close()
            conn.close()
            return redirect(url_for('Registro'))

        cursor.execute("SELECT id_delegacion FROM delegaciones WHERE id_delegacion = %s", (id_delegacion,))
        if not cursor.fetchone():
            flash("❌ La delegación seleccionada no es válida")
            cursor.close()
            conn.close()
            return redirect(url_for('Registro'))

        sql = """INSERT INTO usuarios (nombre, email, contraseña, rol, tipo, id_delegacion)
                 VALUES (%s, %s, %s, 'usuario', %s, %s)"""
        cursor.execute(sql, (nombre, email, contraseña, tipo_usuario, id_delegacion))
        conn.commit()
        flash("✅ Registro exitoso. Ya puedes iniciar sesión con tus datos")
    except Exception as e:
        flash(f"❌ Error al registrar: {str(e)}")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('Sesion'))

@app.route('/cerrar_sesion')
def cerrar_sesion():
    session.clear()
    flash("✅ Sesión cerrada")
    return redirect(url_for('Inicio'))


@app.route('/admin/usuarios')
def admin_usuarios():
    if solo_admin(): return solo_admin()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id_usuario, nombre, email, rol, tipo FROM usuarios ORDER BY nombre")
    usuarios = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_usuarios.html', usuarios=usuarios)

@app.route('/admin/asignar_roles')
def admin_asignar_roles():
    if solo_admin(): return solo_admin()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id_usuario, nombre, email, rol, tipo FROM usuarios ORDER BY nombre")
    usuarios = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_roles.html', usuarios=usuarios)

@app.route('/admin/cambiar_rol/<int:id_usuario>', methods=['POST'])
def cambiar_rol(id_usuario):
    if solo_admin(): return solo_admin()
    nuevo_rol = request.form['nuevo_rol'].strip()
    clave = request.form.get('clave_admin', '').strip()

    if nuevo_rol == 'admin' and clave != CLAVE_ADMIN:
        flash("❌ Clave incorrecta para asignar rol de administrador")
        return redirect(url_for('admin_asignar_roles'))

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if nuevo_rol == 'admin':
            cursor.execute("UPDATE usuarios SET rol = 'admin', tipo = 'admin' WHERE id_usuario = %s", (id_usuario,))
        else:
            cursor.execute("UPDATE usuarios SET rol = 'usuario', tipo = %s WHERE id_usuario = %s", (nuevo_rol, id_usuario))
        conn.commit()
        flash("✅ Rol actualizado correctamente")
    except Exception as e:
        flash(f"❌ Error: {str(e)}")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('admin_asignar_roles'))

@app.route('/admin/usuarios/eliminar/<int:id_usuario>')
def eliminar_usuario(id_usuario):
    if solo_admin(): return solo_admin()
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM solicitudes WHERE id_usuario = %s", (id_usuario,))
        cursor.execute("DELETE FROM servicios WHERE id_usuario = %s", (id_usuario,))
        cursor.execute("DELETE FROM usuarios WHERE id_usuario = %s", (id_usuario,))
        conn.commit()
        flash("✅ Usuario eliminado correctamente")
    except Exception as e:
        flash(f"❌ Error: {str(e)}")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('admin_usuarios'))

@app.route('/admin/servicios')
def admin_servicios():
    if solo_admin(): return solo_admin()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    sql = """SELECT s.id_servicio, s.nombre, s.categoria, s.disponibilidad, s.contacto, u.nombre AS propietario
             FROM servicios s JOIN usuarios u ON s.id_usuario = u.id_usuario
             ORDER BY s.nombre"""
    cursor.execute(sql)
    servicios = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_servicios.html', servicios=servicios)

@app.route('/admin/delegaciones')
def admin_delegaciones():
    if solo_admin(): return solo_admin()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id_delegacion, nombre, direccion, contacto FROM delegaciones ORDER BY nombre")
    delegaciones = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_delegaciones.html', delegaciones=delegaciones)

@app.route('/admin/delegaciones/agregar', methods=['POST'])
def agregar_delegacion():
    if solo_admin(): return solo_admin()
    nombre = request.form['nombre'].strip()
    direccion = request.form['direccion'].strip()
    contacto = request.form.get('contacto', '').strip()
    if not nombre or not direccion:
        flash("❌ Completa todos los campos")
        return redirect(url_for('admin_delegaciones'))
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO delegaciones (nombre, direccion, contacto) VALUES (%s, %s, %s)", (nombre, direccion, contacto))
        conn.commit()
        flash("✅ Delegación agregada exitosamente")
    except Exception as e:
        flash(f"❌ Error: {str(e)}")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('admin_delegaciones'))

@app.route('/admin/delegaciones/editar/<int:id_delegacion>', methods=['POST'])
def editar_delegacion(id_delegacion):
    if solo_admin(): return solo_admin()
    nombre = request.form['nombre'].strip()
    direccion = request.form['direccion'].strip()
    contacto = request.form.get('contacto', '').strip()
    if not nombre or not direccion:
        flash("❌ Completa todos los campos")
        return redirect(url_for('admin_delegaciones'))
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE delegaciones SET nombre = %s, direccion = %s, contacto = %s WHERE id_delegacion = %s", (nombre, direccion, contacto, id_delegacion))
        conn.commit()
        flash("✅ Delegación actualizada correctamente")
    except Exception as e:
        flash(f"❌ Error: {str(e)}")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('admin_delegaciones'))

@app.route('/admin/delegaciones/eliminar/<int:id_delegacion>')
def eliminar_delegacion(id_delegacion):
    if solo_admin(): return solo_admin()
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id_usuario FROM usuarios WHERE id_delegacion = %s LIMIT 1", (id_delegacion,))
        if cursor.fetchone():
            flash("❌ No se puede borrar: hay usuarios registrados en esta delegación")
            return redirect(url_for('admin_delegaciones'))
        cursor.execute("DELETE FROM delegaciones WHERE id_delegacion = %s", (id_delegacion,))
        conn.commit()
        flash("✅ Delegación eliminada correctamente")
    except Exception as e:
        flash(f"❌ Error: {str(e)}")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('admin_delegaciones'))

@app.route('/admin/solicitudes')
def admin_solicitudes():
    if solo_admin(): return solo_admin()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    sql = """SELECT s.id_solicitud, s.fecha, s.estado, s.comentarios,
                    u.nombre AS usuario, sv.nombre AS servicio
             FROM solicitudes s
             JOIN usuarios u ON s.id_usuario = u.id_usuario
             JOIN servicios sv ON s.id_servicio = sv.id_servicio
             ORDER BY s.fecha DESC"""
    cursor.execute(sql)
    solicitudes = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_solicitudes.html', solicitudes=solicitudes)

if __name__ == '__main__':
    app.run(debug=True)