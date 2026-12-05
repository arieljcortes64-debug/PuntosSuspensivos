import socket
import json
import threading

PORT = 5555
conectado = True


def enviar_mensaje(sock, datos):
    mensaje = (json.dumps(datos) + "\n").encode("utf-8")
    sock.sendall(mensaje)


def escuchar_servidor(cliente):
    global conectado
    buffer = ""

    try:
        while conectado:
            chunk = cliente.recv(1024)
            if not chunk:
                print("\n[CLIENTE] El servidor (Jugador 1) cerró la conexión.")
                conectado = False
                break
            buffer += chunk.decode("utf-8")

            while "\n" in buffer:
                linea, buffer = buffer.split("\n", 1)
                if not linea.strip():
                    continue
                mensaje = json.loads(linea)
                tipo = mensaje.get("tipo")

                if tipo == "estado_inicial":
                    print(
                        f"\n[CLIENTE] Conectado como Jugador {mensaje['jugador_asignado']}"
                    )
                    print(f"[CLIENTE] Estado inicial recibido: {mensaje['jugadores']}")
                elif tipo == "desconexion":
                    print("\n[CLIENTE] El Jugador 1 abandonó la partida.")
                    conectado = False
                    break
                else:
                    print(f"\n[SERVIDOR -> JUGADOR 2]: {mensaje}")

    except (ConnectionResetError, OSError):
        if conectado:
            print("\n[CLIENTE] Se perdió la conexión con el servidor.")
        conectado = False


def iniciar_cliente():
    global conectado
    ip_servidor = input("Ingresa la IP del servidor (Enter para 127.0.0.1): ").strip()
    if not ip_servidor:
        ip_servidor = "127.0.0.1"

    cliente = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        print(f"[CLIENTE - JUGADOR 2] Conectando a {ip_servidor}:{PORT}...")
        cliente.connect((ip_servidor, PORT))
        print("[CLIENTE] ¡Conexión establecida con el Jugador 1!")

        hilo_receptor = threading.Thread(
            target=escuchar_servidor, args=(cliente,), daemon=True
        )
        hilo_receptor.start()

        print(
            "[CLIENTE] Escribe una acción de prueba (ej: W, A, S, D, DISPARO) o 'salir':"
        )
        while conectado:
            accion = input("Jugador 2 > ").strip()
            if not conectado:
                break
            if accion.lower() == "salir":
                conectado = False
                break

            paquete = {"tipo": "input", "jugador": 2, "accion": accion}
            enviar_mensaje(cliente, paquete)
    except ConnectionRefusedError:
        print(
            f"[CLIENTE] No se pudo conectar a {ip_servidor}:{PORT}. ¿Está iniciado server.py?"
        )

    except (BrokenPipeError, ConnectionResetError, KeyboardInterrupt):
        print("\n[CLIENTE] Cerrando cliente...")
    finally:
        conectado = False
        cliente.close()
        print("[CLIENTE] Socket cerrado correctamente.")


if __name__ == "__main__":
    iniciar_cliente()
