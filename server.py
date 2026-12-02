import socket
import json
import threading

HOST = "0.0.0.0"
PORT = 5555

estado_inicial = {
    "tipo": "estado_inicial",
    "jugador_asignado": 2,
    "jugadores": {
        "1": {"x": 150, "y": 540, "vidas": 3},
        "2": {"x": 1650, "y": 540, "vidas": 3},
    },
}

conectado = True


def obtener_ip_lan():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "127.0.0.1"


def enviar_mensaje(sock, datos):
    mensaje = (json.dumps(datos) + "\n").encode("utf-8")
    sock.sendall(mensaje)


def escuchar_cliente(conn):
    global conectado
    buffer = ""

    try:
        while conectado:
            chunk = conn.recv(1024)
            if not chunk:
                print("\n[SERVIDOR] El jugador 2 se ha desconectado.")
                conectado = False
                break
            buffer += chunk.decode("utf-8")

            while "\n" in buffer:
                linea, buffer = buffer.split("\n", 1)
                if not linea.strip():
                    continue

                mensaje = json.loads(linea)
                print(f"\n[JUGADOR 2 -> SERVIDOR]: {mensaje}")

    except (ConnectionResetError, OSError):
        if conectado:
            print("\n[SERVIDOR] Se perdió la conecxión con el Jugador 2.")
            conectado = False


def iniciar_servidor():
    global conectado
    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    conn = None
    try:
        servidor.bind((HOST, PORT))
        servidor.listen(1)

        ip_lan = obtener_ip_lan()
        print(
            f"[SERVIDOR - JUGADOR 1] Escuchando en {ip_lan}: {PORT} (o 127.0.0.1 en esta PC)"
        )
        print("[SERVIDOR] Esperando conexión del Jugador 2...")

        conn, addr = servidor.accept()
        print(f"[SERVIDOR] Jugador 2 conectado desde {addr[0]}: {addr[1]}")

        enviar_mensaje(conn, estado_inicial)
        print("[SERVIDOR] Estado inicial enviado al Jugador 2.")

        hilo_receptor = threading.Thread(
            target=escuchar_cliente, args=(conn,), daemon=True
        )
        hilo_receptor.start()

        print(
            "[SERVIDOR] Escribe una acción de prueba (ej: W, A, S, D, DISPARO) o 'salir':"
        )
        while conectado:
            accion = input("Jugador 1 >").strip()
            if not conectado:
                break
            if accion.lower() == "salir":
                enviar_mensaje(conn, {"tipo": "desconexión", "jugador": 1})
                conectado = False
                break

            paquete = {"tipo": "estado", "jugador": 1, "accion": accion}
            enviar_mensaje(conn, paquete)
    except (BrokenPipeError, ConnectionResetError, KeyboardInterrupt):
        print("\n[SERVIDOR] Cerrando servidor...")
    finally:
        conectado = False
        if conn:
            conn.close()
        servidor.close()
        print("[SERVIDOR] Sockets cerrados correctamente.")


if __name__ == "__main__":
    iniciar_servidor()
