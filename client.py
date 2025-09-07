import socketio
import sys
import threading

# Creamos una instancia de cliente de Socket.IO
sio = socketio.Client()

# --- Definición de los manejadores de eventos ---

@sio.event
def connect():
    """Se ejecuta al conectar con éxito."""
    print("\n=====================================")
    print("  CONECTADO AL SERVIDOR DE CHAT")
    print(f"  Tu ID es: {sio.sid}")
    print("=====================================")
    print("\nComandos:")
    print("  - Escribe un mensaje y pulsa Enter (chat público).")
    print("  - Mensaje privado: /p <ID_destinatario> <mensaje>")
    print("  - Salir: /exit\n")

@sio.event
def connect_error(data):
    """Se ejecuta si la conexión falla."""
    print(f"\n[ERROR] No se pudo conectar al servidor: {data}")

@sio.event
def disconnect():
    """Se ejecuta al ser desconectado."""
    print("\n[INFO] Desconectado del servidor.")

@sio.on('user_list')
def on_user_list(users):
    """Muestra la lista de usuarios actualizada."""
    user_str = ", ".join([f"{u[:6]}..." for u in users])
    # Usamos \r para sobreescribir la línea actual y no interferir con la entrada del usuario
    sys.stdout.write(f"\r[USUARIOS: {len(users)}] -> {user_str}\n> ")
    sys.stdout.flush()

@sio.on('new_public_message')
def on_new_public_message(data):
    """Muestra un mensaje público entrante."""
    sender_id = data['sender'][:6]
    if data['sender'] != sio.sid:
        sys.stdout.write(f"\r[Público de {sender_id}]: {data['message']}\n> ")
        sys.stdout.flush()

@sio.on('new_private_message')
def on_new_private_message(data):
    """Muestra un mensaje privado entrante."""
    sender_id = data['sender'][:6]
    # El servidor nos envía nuestros propios mensajes privados como confirmación
    if data['sender'] == sio.sid:
        sys.stdout.write(f"\r[Tú -> privado]: {data['message']}\n> ")
    else:
        sys.stdout.write(f"\r[Privado de {sender_id}]: {data['message']}\n> ")
    sys.stdout.flush()

@sio.on('error')
def on_error(data):
    """Muestra un error del servidor."""
    sys.stdout.write(f"\r[ERROR DEL SERVIDOR]: {data['message']}\n> ")
    sys.stdout.flush()

def input_loop():
    """
    Bucle principal para leer la entrada del usuario y enviarla al servidor.
    Se ejecuta en un hilo separado para no bloquear los mensajes entrantes.
    """
    while sio.connected:
        try:
            message = input("> ")
            if not sio.connected:
                break

            if message.lower() == '/exit':
                sio.disconnect()
                break
            
            parts = message.split(" ")
            if parts[0] == '/p' and len(parts) >= 3:
                recipient = parts[1]
                msg_content = " ".join(parts[2:])
                sio.emit('private_message', {'recipient_sid': recipient, 'message': msg_content})
            else:
                sio.emit('public_message', message)
        except (KeyboardInterrupt, EOFError):
            break
    sio.disconnect()


if __name__ == '__main__':
    # Asegúrate de que el servidor esté corriendo en esta URL
    server_url = 'http://localhost:8080'
    try:
        sio.connect(server_url)
        
        # Iniciar el bucle de entrada en un hilo para no bloquear al cliente
        input_thread = threading.Thread(target=input_loop)
        input_thread.daemon = True
        input_thread.start()

        # Esperar a que la conexión termine
        sio.wait()

    except socketio.exceptions.ConnectionError:
        print(f"[ERROR] No se pudo encontrar un servidor en {server_url}. ¿Está corriendo?")
    except (KeyboardInterrupt, EOFError):
        print("\nCerrando cliente.")
