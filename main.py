import os
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit, send

app = Flask(__name__)
# Es una buena práctica configurar una clave secreta para las sesiones de Flask.
# En un proyecto real, esto debería cargarse desde una variable de entorno.
app.config['SECRET_KEY'] = 'a_very_secret_key'
# Añadimos cors_allowed_origins="*" para permitir conexiones desde cualquier origen.
# Esto soluciona el problema de que los mensajes no se muestren en el navegador.
socketio = SocketIO(app, async_mode='eventlet', cors_allowed_origins="*")

# Diccionario para almacenar los usuarios conectados y su ID de sesión (sid)
connected_users = {}

@app.route('/')
def index():
    """Sirve el archivo principal de la aplicación."""
    return render_template('index.html')

@socketio.on('connect')
def handle_connect():
    """
    Se ejecuta cuando un cliente se conecta.
    Lo registra y notifica a los demás.
    """
    connected_users[request.sid] = request.sid
    print(f'Cliente conectado: {request.sid}')
    print(f'Clientes actuales: {list(connected_users.values())}')
    emit('user_list', list(connected_users.values()), broadcast=True)

@socketio.on('disconnect')
def handle_disconnect():
    """
    Se ejecuta cuando un cliente se desconecta.
    Lo elimina del registro y notifica a los demás.
    """
    if request.sid in connected_users:
        del connected_users[request.sid]
    print(f'Cliente desconectado: {request.sid}')
    print(f'Clientes actuales: {list(connected_users.values())}')
    emit('user_list', list(connected_users.values()), broadcast=True)

@socketio.on('public_message')
def handle_public_message(message):
    """
    Reenvía un mensaje público a todos los clientes.
    """
    print(f'Mensaje público recibido de {request.sid}: {message}')
    emit('new_public_message', {'sender': request.sid, 'message': message}, broadcast=True)

@socketio.on('private_message')
def handle_private_message(data):
    """
    Envía un mensaje privado a un destinatario específico.
    'data' debe ser un diccionario con 'recipient_sid' y 'message'.
    """
    recipient_sid = data['recipient_sid']
    message = data['message']
    sender_sid = request.sid

    if recipient_sid in connected_users:
        # Envía el mensaje al destinatario
        emit('new_private_message', {'sender': sender_sid, 'message': message}, room=recipient_sid)
        # Envía una copia de confirmación al remitente
        emit('new_private_message', {'sender': sender_sid, 'message': f'(Mensaje privado para {recipient_sid}): {message}'}, room=sender_sid)
        print(f'Mensaje privado de {sender_sid} a {recipient_sid}: {message}')
    else:
        # Opcional: notificar al remitente si el destinatario no está conectado
        emit('error', {'message': f'El usuario {recipient_sid} no está conectado.'}, room=sender_sid)
        print(f'Error: Intento de mensaje privado de {sender_sid} a un usuario no conectado {recipient_sid}')


if __name__ == '__main__':
    # Usamos os.environ.get para leer el puerto de las variables de entorno,
    # con 8080 como valor por defecto si no se encuentra.
    port = int(os.environ.get('PORT', 8080))
    # Usamos socketio.run para iniciar el servidor.
    socketio.run(app, host='0.0.0.0', port=port, debug=True)
