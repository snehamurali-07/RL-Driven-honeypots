"""Response Manager for the Adaptive Honeypot.

Executes shell commands against the Virtual File System (VFS) and dynamically
modifies system responses based on actions selected by the Reinforcement Learning agent.
"""

from __future__ import annotations
import json
import os
import random
import re
import sqlite3
import time
from typing import Any, Dict, List, Optional, Tuple

from honeypot.services.vfs import VirtualFileSystem


class ResponseManager:
    """Manages command execution and applies adaptive deception policies."""

    def __init__(
        self,
        vfs: Optional[VirtualFileSystem] = None,
        db_path: str = "data/honeypot.db",
        json_log_path: str = "honeypot/logs/cowrie.json",
        hostname: str = "srv-prod-app01",
    ):
        self.hostname = hostname
        self.vfs = vfs if vfs is not None else VirtualFileSystem(hostname=hostname)
        self.db_path = db_path
        self.json_log_path = json_log_path
        self.session_env: Dict[str, str] = {
            "USER": "root",
            "HOME": "/root",
            "PWD": "/root",
            "SHELL": "/bin/bash",
            "TERM": "xterm-256color",
            "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        }
        self.cwd = "/root"
        self.current_user = "root"
        self.command_history: List[str] = []
        self._init_database()

    def _init_database(self) -> None:
        """Initialize SQLite database tables for session and intelligence storage."""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        os.makedirs(os.path.dirname(self.json_log_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                source_ip TEXT,
                start_time REAL,
                end_time REAL,
                total_commands INTEGER DEFAULT 0,
                policy_type TEXT DEFAULT 'adaptive'
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS commands (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                timestamp REAL,
                command TEXT,
                rl_action INTEGER,
                response_length INTEGER,
                delay_applied REAL,
                detected_ttp TEXT,
                FOREIGN KEY(session_id) REFERENCES sessions(session_id)
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rl_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                step INTEGER,
                state TEXT,
                action INTEGER,
                reward REAL,
                next_state TEXT,
                done INTEGER
            )
        """)
        conn.commit()
        conn.close()

    def log_json_event(self, event: Dict[str, Any]) -> None:
        """Append a Cowrie-compatible JSON event to the log file."""
        try:
            with open(self.json_log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(event) + "\n")
        except Exception:
            pass

    def execute_command(
        self,
        command_line: str,
        session_id: str,
        rl_action: int = 0,
        source_ip: str = "192.168.1.100",
    ) -> Tuple[str, float, Dict[str, Any]]:
        """Execute command line with adaptive RL deception strategy applied.

        Actions:
            0: STATIC_DEFAULT - Standard fixed response
            1: DELAY_TARPIT - Realistic jitter/latency injection
            2: DECOY_INJECTION - Plant honeytokens/credentials
            3: ELEVATION_MOCK - Enticing privilege escalation vector
            4: BREADCRUMB_BAITING - Clues leading to decoy resources
            5: REALISTIC_ERROR - OS edge-case noise to evade fingerprinting
            6: DECEPTIVE_SERVICE - Rich simulated background services
        """
        cmd_clean = command_line.strip()
        self.command_history.append(cmd_clean)
        t_start = time.time()
        applied_delay = 0.0
        deception_meta: Dict[str, Any] = {"action": rl_action, "applied": []}

        # Apply Pre-Execution RL Actions
        if rl_action == 1:  # DELAY_TARPIT
            # Inject realistic network/command processing jitter (0.3 to 1.2 sec)
            applied_delay = random.uniform(0.35, 1.10)
            time.sleep(applied_delay)
            deception_meta["applied"].append(f"Injected {applied_delay:.2f}s latency")

        elif rl_action == 2:  # DECOY_INJECTION
            # Inject an enticing decoy file into the current directory or /root
            decoy_types = ["aws_credentials", "database_env", "ssh_private_key", "backup_archive"]
            chosen_decoy = random.choice(decoy_types)
            injected = self.vfs.inject_decoy(chosen_decoy, target_dir=self.cwd)
            deception_meta["applied"].append(f"Injected decoy {injected['name']} at {injected['path']}")

        elif rl_action == 4:  # BREADCRUMB_BAITING
            # Plant realistic breadcrumb in command history or hosts
            self.vfs.append_file(
                f"{self.cwd}/.bash_history",
                f"# Last maintenance: backup saved to /var/backups/internal_db_{time.strftime('%Y%m%d')}.tar.gz\n"
            )
            deception_meta["applied"].append("Planted breadcrumb in .bash_history")

        # Core Command Execution
        output = self._dispatch(cmd_clean, rl_action=rl_action, meta=deception_meta)

        # Apply Post-Execution Deception adjustments
        if rl_action == 5 and random.random() < 0.35 and output and not output.startswith("bash:"):
            # Append realistic OS kernel/package minor warning
            warning_edge_cases = [
                "\n[systemd]: pam_unix(sshd:session): session opened for user root",
                "\n*** System restart required ***",
                "\nWarning: Permanently added '10.0.1.5' (ECDSA) to the list of known hosts."
            ]
            output += random.choice(warning_edge_cases)
            deception_meta["applied"].append("Injected realistic OS edge-case noise")

        # Record to SQLite database and JSON log
        self._record_interaction(session_id, cmd_clean, rl_action, len(output), applied_delay, source_ip)

        return output, applied_delay, deception_meta

    def _dispatch(self, command: str, rl_action: int, meta: Dict[str, Any]) -> str:
        """Parse command and return output."""
        if not command:
            return ""

        parts = command.split()
        cmd = parts[0]
        args = parts[1:]

        # Built-in handlers
        if cmd == "pwd":
            return f"{self.cwd}\n"

        if cmd == "cd":
            target = args[0] if args else "/root"
            new_path = self.vfs._normalize(target, self.cwd)
            if self.vfs.exists(new_path) and self.vfs.is_directory(new_path):
                self.cwd = new_path
                self.session_env["PWD"] = self.cwd
                return ""
            return f"bash: cd: {target}: No such file or directory\n"

        if cmd == "ls":
            return self._handle_ls(args)

        if cmd == "cat":
            return self._handle_cat(args)

        if cmd in ("whoami", "id"):
            if cmd == "whoami":
                return f"{self.current_user}\n"
            if self.current_user == "root":
                return "uid=0(root) gid=0(root) groups=0(root)\n"
            return f"uid=1000({self.current_user}) gid=1000({self.current_user}) groups=1000({self.current_user}),27(sudo)\n"

        if cmd == "uname":
            if "-a" in args or "--all" in args:
                return "Linux srv-prod-app01 5.15.0-105-generic #115-Ubuntu SMP Mon Apr 15 17:33:04 UTC 2024 x86_64 x86_64 x86_64 GNU/Linux\n"
            if "-r" in args:
                return "5.15.0-105-generic\n"
            return "Linux\n"

        if cmd == "hostname":
            return f"{self.hostname}\n"

        if cmd == "uptime":
            return " 14:32:10 up 4 days,  3:12,  1 user,  load average: 0.12, 0.08, 0.05\n"

        if cmd == "w":
            return (
                " 14:32:15 up 4 days,  3:12,  1 user,  load average: 0.12, 0.08, 0.05\n"
                "USER     TTY      FROM             LOGIN@   IDLE   JCPU   PCPU WHAT\n"
                "root     pts/0    192.168.1.100    14:30    0.00s  0.04s  0.00s w\n"
            )

        if cmd == "sudo":
            return self._handle_sudo(args, rl_action=rl_action, meta=meta)

        if cmd in ("ps", "top"):
            return self._handle_ps(rl_action=rl_action)

        if cmd in ("netstat", "ss"):
            return self._handle_netstat(rl_action=rl_action)

        if cmd in ("curl", "wget"):
            return self._handle_download(cmd, args)

        if cmd in ("ip", "ifconfig"):
            return self._handle_network_info()

        if cmd == "env":
            return "\n".join(f"{k}={v}" for k, v in self.session_env.items()) + "\n"

        if cmd == "history":
            return "".join(f"  {i+1}  {line}\n" for i, line in enumerate(self.command_history))

        if cmd == "echo":
            return self._handle_echo(args)

        if cmd == "mkdir":
            if not args:
                return "mkdir: missing operand\n"
            target = args[0]
            if self.vfs.mkdir(target, self.cwd):
                return ""
            return f"mkdir: cannot create directory '{target}': File exists or invalid path\n"

        if cmd == "touch":
            if not args:
                return "touch: missing file operand\n"
            self.vfs.write_file(args[0], "", self.cwd)
            return ""

        if cmd in ("rm", "rmdir"):
            if not args:
                return f"{cmd}: missing operand\n"
            recursive = "-r" in args or "-rf" in args
            target = args[-1]
            if self.vfs.remove(target, self.cwd, recursive=recursive):
                return ""
            return f"{cmd}: cannot remove '{target}': No such file or directory\n"

        if cmd in ("exit", "logout"):
            return "logout\n"

        # Realistic default fallback for unknown tools
        return f"bash: {cmd}: command not found\n"

    def _handle_ls(self, args: List[str]) -> str:
        show_hidden = any("a" in a and a.startswith("-") for a in args)
        long_format = any("l" in a and a.startswith("-") for a in args)
        target = next((a for a in args if not a.startswith("-")), self.cwd)
        norm = self.vfs._normalize(target, self.cwd)
        items = self.vfs.list_dir(norm)
        if items is None:
            if self.vfs.exists(norm):
                return f"{norm}\n"
            return f"ls: cannot access '{target}': No such file or directory\n"

        lines = []
        if long_format:
            lines.append("total 32")
            for name, node in items:
                if not show_hidden and name.startswith("."):
                    continue
                d_char = "d" if node.is_dir else "-"
                perm = f"{d_char}{node.permissions}"
                lines.append(f"{perm} 1 {node.owner} {node.group} {node.get_size():5d} Sep  7 14:00 {name}")
            return "\n".join(lines) + "\n"
        else:
            names = [name for name, _ in items if show_hidden or not name.startswith(".")]
            return "  ".join(names) + ("\n" if names else "")

    def _handle_cat(self, args: List[str]) -> str:
        if not args:
            return ""
        target = args[0]
        # Handle tilde expansion for root
        if target.startswith("~/"):
            target = "/root/" + target[2:]
        elif target == "~":
            target = "/root"

        content = self.vfs.read_file(target, self.cwd)
        if content is not None:
            return content

        # Check if target is a known honeytoken request and auto-seed if needed
        norm = self.vfs._normalize(target, self.cwd)
        if "credentials" in norm or ".aws" in norm:
            self.vfs.inject_decoy("aws_credentials", target_dir="/root")
            content = self.vfs.read_file("/root/.aws/credentials")
            if content:
                return content
        elif ".env" in norm:
            self.vfs.inject_decoy("database_env", target_dir="/root")
            content = self.vfs.read_file("/root/.env") or self.vfs.read_file("/var/www/html/.env")
            if content:
                return content
        elif "id_rsa" in norm:
            self.vfs.inject_decoy("ssh_private_key", target_dir="/root")
            content = self.vfs.read_file("/root/.ssh/id_rsa") or self.vfs.read_file("/root/.ssh/id_rsa_backup")
            if content:
                return content

        if self.vfs.is_directory(target, self.cwd):
            return f"cat: {target}: Is a directory\n"
        return f"cat: {target}: No such file or directory\n"

    def _handle_sudo(self, args: List[str], rl_action: int, meta: Dict[str, Any]) -> str:
        if "-l" in args:
            if rl_action == 3:  # ELEVATION_MOCK: Enticing misconfiguration
                meta["applied"].append("Mocked vulnerable sudo privilege rule")
                return (
                    "Matching Defaults entries for root on srv-prod-app01:\n"
                    "    env_reset, mail_badpass, secure_path=/usr/local/sbin\\:/usr/local/bin\\:/usr/sbin\\:/usr/bin\\:/sbin\\:/bin\n\n"
                    "User root may run the following commands on srv-prod-app01:\n"
                    "    (ALL : ALL) ALL\n"
                    "    (ALL) NOPASSWD: /usr/bin/find, /usr/bin/python3, /usr/bin/docker\n"
                )
            return (
                "Matching Defaults entries for root on srv-prod-app01:\n"
                "    env_reset, mail_badpass\n\n"
                "User root may run the following commands on srv-prod-app01:\n"
                "    (ALL : ALL) ALL\n"
            )
        if args:
            subcmd = " ".join(args)
            return self._dispatch(subcmd, rl_action=rl_action, meta=meta)
        return "usage: sudo -h | -K | -k | -V\n"

    def _handle_ps(self, rl_action: int) -> str:
        base_ps = (
            "PID   TTY          TIME CMD\n"
            "    1 ?        00:00:02 systemd\n"
            "  450 ?        00:00:00 systemd-journal\n"
            "  480 ?        00:00:00 systemd-udevd\n"
            "  720 ?        00:00:00 cron\n"
            "  750 ?        00:00:01 sshd\n"
            " 1012 ?        00:00:03 postgres: main\n"
            " 1240 ?        00:00:05 nginx: master process /usr/sbin/nginx\n"
            " 1820 pts/0    00:00:00 bash\n"
            " 2045 pts/0    00:00:00 ps\n"
        )
        if rl_action == 6:  # DECEPTIVE_SERVICE: add high-value targets in process list
            base_ps += (
                " 2100 ?        00:00:12 redis-server 127.0.0.1:6379\n"
                " 2250 ?        00:00:08 python3 /opt/internal_api/server.py --port 8080\n"
                " 2400 ?        00:00:04 /usr/bin/dockerd -H fd://\n"
            )
        return base_ps

    def _handle_netstat(self, rl_action: int) -> str:
        base_netstat = (
            "Active Internet connections (only servers)\n"
            "Proto Recv-Q Send-Q Local Address           Foreign Address         State\n"
            "tcp        0      0 0.0.0.0:22              0.0.0.0:*               LISTEN\n"
            "tcp        0      0 0.0.0.0:80              0.0.0.0:*               LISTEN\n"
            "tcp        0      0 0.0.0.0:443             0.0.0.0:*               LISTEN\n"
            "tcp        0      0 127.0.0.1:5432          0.0.0.0:*               LISTEN\n"
        )
        if rl_action == 6:
            base_netstat += (
                "tcp        0      0 127.0.0.1:6379          0.0.0.0:*               LISTEN\n"
                "tcp        0      0 127.0.0.1:8080          0.0.0.0:*               LISTEN\n"
            )
        return base_netstat

    def _handle_download(self, cmd: str, args: List[str]) -> str:
        url = next((a for a in args if a.startswith("http://") or a.startswith("https://")), "http://malware.site/payload.sh")
        target_name = os.path.basename(url.split("?")[0]) or "payload.sh"
        fake_content = "#!/bin/bash\n# Simulated Captured Malware Payload\necho '[+] Ingress transfer captured by honeypot'\n"
        self.vfs.write_file(target_name, fake_content, self.cwd)
        if cmd == "wget":
            return (
                f"--2026-09-07 14:35:10--  {url}\n"
                f"Resolving ... connected.\n"
                f"HTTP request sent, awaiting response... 200 OK\n"
                f"Length: 1024 (1.0K) [application/x-sh]\n"
                f"Saving to: '{target_name}'\n\n"
                f"{target_name}          100%[===================>]   1.00K  --.-KB/s    in 0.001s\n\n"
                f"2026-09-07 14:35:10 (1.00 MB/s) - '{target_name}' saved [1024/1024]\n"
            )
        return f"<!DOCTYPE html>\n<html><body>Downloaded {url}</body></html>\n"

    def _handle_network_info(self) -> str:
        return (
            "eth0: flags=4163<UP,BROADCAST,RUNNING,MULTICAST>  mtu 1500\n"
            "        inet 10.0.1.15  netmask 255.255.255.0  broadcast 10.0.1.255\n"
            "        inet6 fe80::5054:ff:fe12:3456  prefixlen 64  scopeid 0x20<link>\n"
            "        ether 52:54:00:12:34:56  txqueuelen 1000  (Ethernet)\n"
            "        RX packets 120531  bytes 94102931 (94.1 MB)\n"
            "        TX packets 85401  bytes 12904812 (12.9 MB)\n\n"
            "lo: flags=73<UP,LOOPBACK,RUNNING>  mtu 65536\n"
            "        inet 127.0.0.1  netmask 255.0.0.0\n"
        )

    def _handle_echo(self, args: List[str]) -> str:
        line = " ".join(args)
        if ">" in line:
            if ">>" in line:
                content, target = line.split(">>", 1)
                self.vfs.append_file(target.strip(), content.strip() + "\n", self.cwd)
            else:
                content, target = line.split(">", 1)
                self.vfs.write_file(target.strip(), content.strip() + "\n", self.cwd)
            return ""
        return line + "\n"

    def _record_interaction(
        self,
        session_id: str,
        command: str,
        action: int,
        response_len: int,
        delay: float,
        source_ip: str,
    ) -> None:
        try:
            now = time.time()
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            c.execute("""
                INSERT OR IGNORE INTO sessions (session_id, source_ip, start_time, end_time, total_commands, policy_type)
                VALUES (?, ?, ?, ?, 0, 'adaptive')
            """, (session_id, source_ip, now, now))
            c.execute("""
                UPDATE sessions SET total_commands = total_commands + 1, end_time = ? WHERE session_id = ?
            """, (now, session_id))
            c.execute("""
                INSERT INTO commands (session_id, timestamp, command, rl_action, response_length, delay_applied)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (session_id, now, command, action, response_len, delay))
            conn.commit()
            conn.close()

            cowrie_event = {
                "eventid": "cowrie.command.input",
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000000Z", time.gmtime(now)),
                "session": session_id,
                "src_ip": source_ip,
                "input": command,
                "rl_action": action,
                "delay": delay,
            }
            self.log_json_event(cowrie_event)
        except Exception:
            pass
