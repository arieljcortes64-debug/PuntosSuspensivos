import json
import socket
import threading
import time

PORT = 5555


def enviar_mensaje(sock, datos):
    mensaje = (json.dumps(datos) + "\n").encode("utf-8")
    sock.sendall(mensaje)


class LANClient:
    """Cliente TCP no bloqueante para partidas LAN (Jugador 2)."""

    def __init__(self, disconnect_timeout=3.0):
        self.disconnect_timeout = disconnect_timeout

        self._lock = threading.Lock()
        self._send_lock = threading.Lock()
        self._sock = None
        self._running = False

        self.connected = False
        self.connecting = False
        self.error_msg = ""
        self.last_ip = "127.0.0.1"
        self.last_port = PORT
        self.last_packet_time = 0.0

        self._match_config = None
        self._latest_state = None
        self._control_events = []
        self._sfx_events = []
        self._connect_gen = 0

    def connect(self, ip, port=PORT, timeout=5.0):
        self.close()
        with self._lock:
            self._connect_gen += 1
            gen = self._connect_gen
        ip = (ip or "127.0.0.1").strip()
        self.last_ip = ip
        self.last_port = port
        self.connecting = True
        self.error_msg = ""
        return self._connect_impl(ip, port, timeout, gen)

    def _connect_impl(self, ip, port, timeout, gen=None):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)

        try:
            sock.connect((ip, port))
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            sock.settimeout(1.0)
        except ConnectionRefusedError:
            sock.close()
            with self._lock:
                if gen is None or gen == self._connect_gen:
                    self.connecting = False
                    self.error_msg = "No se encontró partida en esa IP/puerto."
            return False, self.error_msg
        except (socket.timeout, TimeoutError):
            sock.close()
            with self._lock:
                if gen is None or gen == self._connect_gen:
                    self.connecting = False
                    self.error_msg = "Tiempo de espera agotado. Revisa la IP o la red LAN."
            return False, self.error_msg
        except OSError as exc:
            sock.close()
            with self._lock:
                if gen is None or gen == self._connect_gen:
                    self.connecting = False
                    self.error_msg = f"No se pudo conectar a {ip}:{port} ({exc})."
            return False, self.error_msg

        with self._lock:
            if gen is not None and gen != self._connect_gen:
                try:
                    sock.close()
                except OSError:
                    pass
                return False, "Conexión cancelada."
            self._sock = sock
            self._running = True
            self.connected = True
            self.connecting = False
            self.error_msg = ""
            self.last_packet_time = time.monotonic()

        recv_thread = threading.Thread(
            target=self._recv_loop, args=(sock,), daemon=True
        )
        recv_thread.start()
        return True, ""

    def connect_async(self, ip, port=PORT, timeout=5.0):
        """Inicia la conexión en un hilo en segundo plano para no congelar Pygame."""
        if self.connecting:
            return
        self.close()
        with self._lock:
            self._connect_gen += 1
            gen = self._connect_gen
        ip = (ip or "127.0.0.1").strip()
        self.last_ip = ip
        self.last_port = port
        self.connecting = True
        self.error_msg = ""

        t = threading.Thread(
            target=self._connect_impl, args=(ip, port, timeout, gen), daemon=True
        )
        t.start()

    def _recv_loop(self, sock):
        buffer = ""
        try:
            while self._running and self.connected:
                try:
                    chunk = sock.recv(8192)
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
                        "Se perdió la conexión con el servidor."
                    )
                    break

                if not chunk:
                    self._mark_disconnected(
                        "El servidor (Jugador 1) cerró la conexión."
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
                    if tipo == "match_config":
                        with self._lock:
                            self._match_config = mensaje
                    elif tipo == "state":
                        with self._lock:
                            self._latest_state = mensaje
                            sfx_list = mensaje.get("sfx")
                            if sfx_list:
                                self._sfx_events.extend(sfx_list)
                    elif tipo == "desconexion":
                        self._mark_disconnected(
                            "El Jugador 1 abandonó la partida."
                        )
                        return
                    elif tipo in ("pause", "retry"):
                        with self._lock:
                            self._control_events.append(mensaje)
                    elif tipo == "ping":
                        pass
        finally:
            self._close_socket(expected=sock)

    def _mark_disconnected(self, msg):
        with self._lock:
            was_connected = self.connected
            self.connected = False
            self.connecting = False
            if was_connected or not self.error_msg:
                self.error_msg = msg
        self._close_socket()

    def _close_socket(self, expected=None):
        with self._lock:
            sock = self._sock
            if expected is not None and sock is not expected:
                return
            self._sock = None
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass

    def _send_packet(self, payload):
        with self._lock:
            sock = self._sock
            is_conn = self.connected
        if not is_conn or sock is None:
            return False

        try:
            with self._send_lock:
                enviar_mensaje(sock, payload)
            return True
        except (BrokenPipeError, ConnectionResetError, socket.timeout, OSError):
            self._mark_disconnected("Se perdió la conexión con el servidor.")
            return False

    def send_input(self, dx, dy, aim, shoot, dash, special):
        payload = {
            "tipo": "input",
            "dx": dx,
            "dy": dy,
            "aim": aim,
            "shoot": bool(shoot),
            "dash": bool(dash),
            "special": bool(special),
        }
        return self._send_packet(payload)

    def send_control(self, tipo, **extra):
        payload = {"tipo": tipo, **extra}
        return self._send_packet(payload)

    def get_match_config(self):
        with self._lock:
            if self._match_config is None:
                return None
            return dict(self._match_config)

    def get_latest_state(self):
        with self._lock:
            if self._latest_state is None:
                return None
            return self._latest_state

    def clear_latest_state(self):
        with self._lock:
            self._latest_state = None
            self._sfx_events.clear()

    def pop_sfx_events(self):
        with self._lock:
            events = list(self._sfx_events)
            self._sfx_events.clear()
        return events

    def pop_control_events(self):
        with self._lock:
            events = list(self._control_events)
            self._control_events.clear()
        return events

    def check_timeout(self):
        """Comprueba si pasó demasiado tiempo sin recibir paquetes del servidor."""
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
                self.send_control("desconexion", jugador=2)
            except Exception:
                pass

        self._running = False
        self.connecting = False
        with self._lock:
            self._connect_gen += 1
            self.connected = False
            self._match_config = None
            self._latest_state = None
            self._control_events.clear()
            self._sfx_events.clear()

        self._close_socket()


if __name__ == "__main__":
    ip_srv = input("Ingresa la IP del servidor (Enter para 127.0.0.1): ").strip()
    cli = LANClient()
    ok, err = cli.connect(ip_srv or "127.0.0.1")
    if not ok:
        print(f"[CLIENTE] {err}")
    else:
        print("[CLIENTE] Conectado. Ctrl+C para salir.")
        try:
            while cli.connected:
                cli.send_control("ping")
                time.sleep(0.5)
        except KeyboardInterrupt:
            print("\n[CLIENTE] Cerrando cliente...")
        finally:
            cli.close()
