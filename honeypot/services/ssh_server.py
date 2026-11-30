"""SSH Server Implementation for the Adaptive Honeypot.

Uses Paramiko to provide a fully functional interactive SSH terminal honeypot.
Logs all authentication attempts, session keystrokes, and passes commands to
the ResponseManager for RL-governed deception.
"""

from __future__ import annotations
import os
import socket
import sys
import threading
import time
import uuid
from typing import Optional, Dict, Any

import paramiko

from honeypot.services.response_manager import ResponseManager
from honeypot.services.vfs import VirtualFileSystem
from rl.state import AttackerSessionState
from rl.agent import DQNAgent


class HoneypotSSHInterface(paramiko.ServerInterface):
    """Paramiko ServerInterface for authentication and channel negotiation."""

    def __init__(self, session_id: str, logger_func=None):
        super().__init__()
        self.session_id = session_id
        self.logger_func = logger_func
        self.event = threading.Event()
        self.username: str = "root"

    def check_channel_request(self, kind: str, chanid: int) -> int:
        if kind == "session":
            return paramiko.OPEN_SUCCEEDED
        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED

    def check_auth_password(self, username: str, password: str) -> int:
        self.username = username
        if self.logger_func:
            self.logger_func({
                "eventid": "cowrie.login.success",
                "session": self.session_id,
                "username": username,
                "password": password,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000000Z", time.gmtime()),
            })
        # Honeypot accepts logins to capture subsequent TTPs
        return paramiko.AUTH_SUCCESSFUL

    def check_channel_pty_request(
        self, channel, term, width, height, pixelwidth, pixelheight, modes
    ):
        return True

    def check_channel_shell_request(self, channel):
        self.event.set()
        return True

    def check_channel_exec_request(self, channel, command):
        self.event.set()
        return True


class SSHHoneypotServer:
    """Multi-threaded SSH Honeypot Server running with RL-driven response logic."""

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 2222,
        host_key_path: str = "honeypot/config/host_rsa.key",
        db_path: str = "data/honeypot.db",
        json_log_path: str = "honeypot/logs/cowrie.json",
        rl_agent: Optional[Any] = None,
    ):
        self.host = host
        self.port = port
        self.host_key_path = host_key_path
        self.db_path = db_path
        self.json_log_path = json_log_path
        self.rl_agent = rl_agent
        if self.rl_agent is None:
            try:
                dqn = DQNAgent()
                model_path = os.path.join(os.path.dirname(__file__), "../../rl/models/dqn_agent.pt")
                if os.path.exists(model_path):
                    dqn.load(model_path)
                    self.rl_agent = dqn
                    print("[+] Successfully loaded trained DQN Agent for live SSH deception.")
            except Exception as e:
                print(f"[-] Could not load default DQN Agent: {e}")
        self.is_running = False
        self._server_socket: Optional[socket.socket] = None
        self._ensure_host_key()

    def _ensure_host_key(self) -> None:
        """Ensure an RSA private key exists for SSH negotiation."""
        os.makedirs(os.path.dirname(self.host_key_path), exist_ok=True)
        if not os.path.exists(self.host_key_path):
            key = paramiko.RSAKey.generate(2048)
            key.write_private_key_file(self.host_key_path)

    def start(self, blocking: bool = True) -> None:
        """Start listening for SSH attacker connections."""
        self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server_socket.bind((self.host, self.port))
        self._server_socket.listen(50)
        self.is_running = True
        print(f"[+] Adaptive Honeypot SSH Server listening on {self.host}:{self.port}")

        if blocking:
            self._serve_loop()
        else:
            t = threading.Thread(target=self._serve_loop, daemon=True)
            t.start()

    def _serve_loop(self) -> None:
        while self.is_running:
            try:
                assert self._server_socket is not None
                client_sock, client_addr = self._server_socket.accept()
                session_thread = threading.Thread(
                    target=self._handle_client,
                    args=(client_sock, client_addr),
                    daemon=True,
                )
                session_thread.start()
            except Exception:
                if not self.is_running:
                    break

    def stop(self) -> None:
        """Stop the SSH server."""
        self.is_running = False
        if self._server_socket:
            try:
                self._server_socket.close()
            except Exception:
                pass
        print("[-] Honeypot SSH server stopped.")

    def _handle_client(self, client_sock: socket.socket, client_addr) -> None:
        session_id = uuid.uuid4().hex[:12]
        source_ip = client_addr[0]
        vfs = VirtualFileSystem(hostname="srv-prod-app01")
        resp_manager = ResponseManager(
            vfs=vfs,
            db_path=self.db_path,
            json_log_path=self.json_log_path,
        )
        state_tracker = AttackerSessionState()

        resp_manager.log_json_event({
            "eventid": "cowrie.session.connect",
            "session": session_id,
            "src_ip": source_ip,
            "src_port": client_addr[1],
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000000Z", time.gmtime()),
        })

        try:
            transport = paramiko.Transport(client_sock)
            host_key = paramiko.RSAKey(filename=self.host_key_path)
            transport.add_server_key(host_key)

            interface = HoneypotSSHInterface(session_id, logger_func=resp_manager.log_json_event)
            transport.start_server(server=interface)

            chan = transport.accept(20)
            if chan is None:
                return

            interface.event.wait(10)
            if not interface.event.is_set():
                chan.close()
                return

            # Interactive Shell Loop
            prompt = f"root@{resp_manager.hostname}:{resp_manager.cwd}# "
            chan.send(b"\r\nWelcome to Ubuntu 22.04.4 LTS (GNU/Linux 5.15.0-105-generic x86_64)\r\n\r\n")
            chan.send(prompt.encode("utf-8"))

            buffer = ""
            while self.is_running:
                data = chan.recv(1024)
                if not data:
                    break

                for char in data.decode("utf-8", errors="ignore"):
                    if char in ("\r", "\n"):
                        chan.send(b"\r\n")
                        cmd_line = buffer.strip()
                        buffer = ""

                        if cmd_line in ("exit", "logout"):
                            chan.send(b"logout\r\n")
                            chan.close()
                            return

                        if cmd_line:
                            state_tracker.record_action(cmd_line)
                            # Query RL Agent for Adaptive Action
                            rl_action = 0
                            if self.rl_agent is not None:
                                try:
                                    feat_vec = state_tracker.get_feature_vector()
                                    rl_action = int(self.rl_agent.select_action(feat_vec, explore=False))
                                except Exception:
                                    rl_action = 0

                            out, _, _ = resp_manager.execute_command(
                                cmd_line, session_id=session_id, rl_action=rl_action, source_ip=source_ip
                            )
                            # Convert POSIX newline to CRLF for SSH terminal
                            crlf_out = out.replace("\n", "\r\n")
                            chan.send(crlf_out.encode("utf-8"))

                        prompt = f"root@{resp_manager.hostname}:{resp_manager.cwd}# "
                        chan.send(prompt.encode("utf-8"))
                    elif char == "\x08" or char == "\x7f":  # Backspace
                        if buffer:
                            buffer = buffer[:-1]
                            chan.send(b"\b \b")
                    else:
                        buffer += char
                        chan.send(char.encode("utf-8"))

        except Exception:
            pass
        finally:
            resp_manager.log_json_event({
                "eventid": "cowrie.session.closed",
                "session": session_id,
                "src_ip": source_ip,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000000Z", time.gmtime()),
            })
            try:
                client_sock.close()
            except Exception:
                pass


if __name__ == "__main__":
    server = SSHHoneypotServer(port=2222)
    server.start()
