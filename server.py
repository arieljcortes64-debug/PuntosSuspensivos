import json
import socket
import threading
import time

HOST = "0.0.0.0"
PORT = 5555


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


class LANServer:
    """Servidor TCP autoritativo no bloqueante para partidas LAN (Host / Jugador 1)."""

    def __init__(self, host=HOST, port=PORT, disconnect_timeout=3.0):
        self.host = host
        self.port = port
        self.disconnect_timeout = disconnect_timeout
        self.ip_lan = obtener_ip_lan()

        self._lock = threading.Lock()
        self._send_lock = threading.Lock()
        self._server_sock = None
        self._client_sock = None
        self._running = False
        self._accepting = False

        self.connected = False
        self.waiting = False
        self.error_msg = ""
        self.client_addr = None
        self.last_packet_time = 0.0

        self._latest_input = None
        self._control_events = []
        self._match_config = None

    def start(self, port=None):
        """Abre el socket servidor y espera al Jugador 2 en un hilo en segundo plano."""
        if port is not None:
            self.port = port

        self.close()
        self.ip_lan = obtener_ip_lan()

        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.settimeout(0.5)
            srv.bind((self.host, self.port))
            srv.listen(1)
        except OSError as exc:
            self.error_msg = f"No se pudo abrir el puerto {self.port}: {exc}"
            self.waiting = False
            self.connected = False
            return False, self.error_msg

        self._server_sock = srv
        self._running = True
        self.connected = False
        self.waiting = True
        self.error_msg = ""

        self._start_accept_thread()
        return True, ""

    def wait_for_reconnect(self):
        """Vuelve a escuchar para permitir que el Jugador 2 se reconecte tras una caída."""
        self._close_client_socket()
        with self._lock:
            self.connected = False
            self.error_msg = ""
            self._latest_input = None

        if self._server_sock is None or not self._running:
            return self.start(self.port)

        self.waiting = True
        self._start_accept_thread()
        return True, ""

    def _start_accept_thread(self):
        if self._accepting:
            return
        self._accepting = True
        t = threading.Thread(target=self._accept_loop, daemon=True)
        t.start()

    def _accept_loop(self):
        try:
            while self._running and self._server_sock is not None:
                try:
                    conn, addr = self._server_sock.accept()
                except socket.timeout:
                    continue
                except OSError:
                    break

                try:
                    conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                    conn.settimeout(1.0)
                except OSError:
                    pass

                with self._lock:
                    self._client_sock = conn
                    self.client_addr = addr
                    self.connected = True
                    self.waiting = False
                    self.error_msg = ""
                    self.last_packet_time = time.monotonic()
                    self._latest_input = None
                    pending_cfg = self._match_config

                if pending_cfg is not None:
                    self.send_match_config(pending_cfg)

                recv_thread = threading.Thread(
                    target=self._recv_loop, args=(conn,), daemon=True
                )
                recv_thread.start()
                break
        finally:
            self._accepting = False

    def _recv_loop(self, conn):
        buffer = ""
        try:
            while self._running and self.connected:
                try:
                    chunk = conn.recv(4096)
                except socket.timeout:
                    if (
                        self.disconnect_timeout > 0
                        and (time.monotonic() - self.last_packet_time)
                        > self.disconnect_timeout
                    ):
                        self._mark_disconnected(
                            "Tiempo de espera agotado. Revisa el cable Ethernet o la red LAN."
                        )
                        break
                    continue
                except (ConnectionResetError, BrokenPipeError, OSError):
                    self._mark_disconnected(
                        "Se perdió la conexión con el Jugador 2."
                    )
                    break

                if not chunk:
                    self._mark_disconnected(
                        "El Jugador 2 cerró la conexión."
                    )
                    break

                self.last_packet_time = time.monotonic()

                try:
                    buffer += chunk.decode("utf-8")
                except UnicodeDecodeError:
                    buffer = ""
                    continue

                while "\n" in buffer:
                    linea, buffer = buffer.split("\n", 1)
                    if not linea.strip():
                        continue
                    try:
                        mensaje = json.loads(linea)
                    except json.JSONDecodeError:
                        continue

                    if not isinstance(mensaje, dict):
                        continue

                    tipo = mensaje.get("tipo")
                    if tipo == "input":
                        with self._lock:
                            self._latest_input = {
                                "dx": mensaje.get("dx", 0),
                                "dy": mensaje.get("dy", 0),
                                "aim": mensaje.get("aim"),
                                "shoot": bool(mensaje.get("shoot", False)),
                                "dash": bool(mensaje.get("dash", False)),
                                "special": bool(mensaje.get("special", False)),
                            }
                    elif tipo == "desconexion":
                        self._mark_disconnected(
                            "El Jugador 2 abandonó la partida."
                        )
                        return
                    elif tipo in ("pause", "retry"):
                        with self._lock:
                            self._control_events.append(mensaje)
                    elif tipo == "ping":
                        pass
        finally:
            self._close_client_socket(expected=conn)

    def _mark_disconnected(self, msg):
        with self._lock:
            was_connected = self.connected
            self.connected = False
            if was_connected or not self.error_msg:
                self.error_msg = msg
        self._close_client_socket()

    def _close_client_socket(self, expected=None):
        with self._lock:
            conn = self._client_sock
            if expected is not None and conn is not expected:
                return
            self._client_sock = None
        if conn is not None:
            try:
                conn.close()
            except OSError:
                pass

    def _send_packet(self, payload):
        with self._lock:
            conn = self._client_sock
            is_conn = self.connected
        if not is_conn or conn is None:
            return False

        try:
            with self._send_lock:
                enviar_mensaje(conn, payload)
            return True
        except (BrokenPipeError, ConnectionResetError, socket.timeout, OSError):
            self._mark_disconnected("Se perdió la conexión con el Jugador 2.")
            return False

    def send_match_config(self, config_dict):
        payload = {"tipo": "match_config", **config_dict}
        with self._lock:
            self._match_config = dict(config_dict)
        return self._send_packet(payload)

    def get_latest_input(self):
        with self._lock:
            if self._latest_input is None:
                return None
            return dict(self._latest_input)

    def send_state(self, state_dict):
        if "tipo" not in state_dict:
            payload = {"tipo": "state", **state_dict}
        else:
            payload = state_dict
        return self._send_packet(payload)

    def send_control(self, tipo, **extra):
        payload = {"tipo": tipo, **extra}
        return self._send_packet(payload)

    def pop_control_events(self):
        with self._lock:
            events = list(self._control_events)
            self._control_events.clear()
        return events

    def check_timeout(self):
        """Comprueba si pasó demasiado tiempo sin recibir paquetes del cliente."""
        if (
            self.connected
            and self.disconnect_timeout > 0
            and (time.monotonic() - self.last_packet_time) > self.disconnect_timeout
        ):
            self._mark_disconnected(
                "Conexión perdida. Reconecta el cable Ethernet o verifica tu red LAN."
            )
            return False
        return self.connected

    def close(self):
        if self.connected:
            try:
                self.send_control("desconexion", jugador=1)
            except Exception:
                pass

        self._running = False
        self.waiting = False
        with self._lock:
            self.connected = False
            self._latest_input = None
            self._control_events.clear()
            self._match_config = None

        self._close_client_socket()

        srv = self._server_sock
        self._server_sock = None
        if srv is not None:
            try:
                srv.close()
            except OSError:
                pass


if __name__ == "__main__":
    srv = LANServer()
    ok, err = srv.start()
    if not ok:
        print(f"[SERVIDOR] Error: {err}")
    else:
        print(f"[SERVIDOR] Escuchando en {srv.ip_lan}:{srv.port}. Ctrl+C para salir.")
        try:
            while True:
                if srv.connected:
                    inp = srv.get_latest_input()
                    if inp:
                        print(f"[SERVIDOR] Input recibido: {inp}")
                    srv.send_control("ping")
                time.sleep(0.5)
        except KeyboardInterrupt:
            print("\n[SERVIDOR] Cerrando servidor...")
        finally:
            srv.close()
