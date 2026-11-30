"""Virtual File System (VFS) for the Adaptive Honeypot.

Provides a realistic in-memory Linux filesystem tree with standard system
files, support for dynamic decoy files, honey-tokens, breadcrumbs,
and permission enforcement.
"""

from __future__ import annotations
import copy
import posixpath
import time
from typing import Dict, Any, Optional, List, Tuple


DEFAULT_PASSWD = """root:x:0:0:root:/root:/bin/bash
daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin
bin:x:2:2:bin:/bin:/usr/sbin/nologin
sys:x:3:3:sys:/dev:/usr/sbin/nologin
sync:x:4:65534:sync:/bin:/bin/sync
games:x:5:60:games:/usr/games:/usr/sbin/nologin
man:x:6:12:man:/var/cache/man:/usr/sbin/nologin
lp:x:7:7:lp:/var/spool/lpd:/usr/sbin/nologin
mail:x:8:8:mail:/var/mail:/usr/sbin/nologin
news:x:9:9:news:/var/spool/news:/usr/sbin/nologin
uucp:x:10:10:uucp:/var/spool/uucp:/usr/sbin/nologin
proxy:x:13:13:proxy:/bin:/usr/sbin/nologin
www-data:x:33:33:www-data:/var/www:/usr/sbin/nologin
backup:x:34:34:backup:/var/backups:/usr/sbin/nologin
list:x:38:38:Mailing List Manager:/var/list:/usr/sbin/nologin
irc:x:39:39:ircd:/run/ircd:/usr/sbin/nologin
gnats:x:41:41:Gnats Bug-Reporting System (admin):/var/lib/gnats:/usr/sbin/nologin
nobody:x:65534:65534:nobody:/nonexistent:/usr/sbin/nologin
systemd-network:x:100:102:systemd Network Management,,,:/run/systemd:/usr/sbin/nologin
systemd-resolve:x:101:103:systemd Resolver,,,:/run/systemd:/usr/sbin/nologin
messagebus:x:102:105::/nonexistent:/usr/sbin/nologin
systemd-timesync:x:103:106:systemd Time Synchronization,,,:/run/systemd:/usr/sbin/nologin
syslog:x:104:110::/home/syslog:/usr/sbin/nologin
_apt:x:105:65534::/nonexistent:/usr/sbin/nologin
sshd:x:106:65534::/run/sshd:/usr/sbin/nologin
ubuntu:x:1000:1000:Ubuntu:/home/ubuntu:/bin/bash
deploy:x:1001:1001:Deployer:/home/deploy:/bin/bash
"""

DEFAULT_SHADOW = """root:$6$rounds=4096$vF9xK1Lm$1y982h...:19700:0:99999:7:::
daemon:*:19700:0:99999:7:::
bin:*:19700:0:99999:7:::
sys:*:19700:0:99999:7:::
www-data:*:19700:0:99999:7:::
sshd:*:19700:0:99999:7:::
ubuntu:$6$rounds=4096$kLm982h...:19700:0:99999:7:::
deploy:$6$rounds=4096$zQw111p...:19700:0:99999:7:::
"""

DEFAULT_HOSTS = """127.0.0.1\tlocalhost
127.0.1.1\tsrv-prod-app01.corp.internal\tsrv-prod-app01
10.0.1.5\tdb-primary.corp.internal\tdb-master
10.0.1.6\tdb-replica.corp.internal\tdb-slave
10.0.2.20\tbackup-vault.corp.internal\tvault
"""

DEFAULT_OS_RELEASE = """NAME="Ubuntu"
VERSION="22.04.4 LTS (Jammy Jellyfish)"
ID=ubuntu
ID_LIKE=debian
PRETTY_NAME="Ubuntu 22.04.4 LTS"
VERSION_ID="22.04"
HOME_URL="https://www.ubuntu.com/"
SUPPORT_URL="https://help.ubuntu.com/"
BUG_REPORT_URL="https://bugs.launchpad.net/ubuntu/"
PRIVACY_POLICY_URL="https://www.ubuntu.com/legal/terms-and-policies/privacy-policy"
UBUNTU_CODENAME=jammy
"""

DEFAULT_CPUINFO = """processor\t: 0
vendor_id\t: GenuineIntel
cpu family\t: 6
model\t\t: 158
model name\t: Intel(R) Xeon(R) Platinum 8259CL CPU @ 2.50GHz
stepping\t: 10
microcode\t: 0x1
cpu MHz\t\t: 2499.998
cache size\t: 36608 KB
physical id\t: 0
siblings\t: 2
core id\t\t: 0
cpu cores\t: 2
fpu\t\t: yes
flags\t\t: fpu vme de pse tsc msr pae mce cx8 apic sep mtrr pge mca cmov pat pse36 clflush mmx fxsr sse sse2 ss ht syscall nx pdpe1gb rdtscp lm constant_tsc rep_good nopl xtopology nonstop_tsc cpuid tsc_known_freq pni pclmulqdq ssse3 fma cx16 pcid sse4_1 sse4_2 x2apic movbe popcnt tsc_deadline_timer aes xsave avx f16c rdrand hypervisor lahf_lm abm 3dnowprefetch invpcid_single pti fsgsbase tsc_adjust bmi1 hle avx2 smep bmi2 erms invpcid rtm mpx rdseed adx smap clflushopt xsaveopt xsavec xgetbv1 xsaves arat md_clear
bogomips\t: 4999.99
clflush size\t: 64
cache_alignment\t: 64
address sizes\t: 46 bits physical, 48 bits virtual
power management:
"""

DEFAULT_MEMINFO = """MemTotal:        8142380 kB
MemFree:         4310544 kB
MemAvailable:    5981200 kB
Buffers:          218400 kB
Cached:          1645200 kB
SwapCached:            0 kB
Active:          2481020 kB
Inactive:         912000 kB
SwapTotal:       2097148 kB
SwapFree:        2097148 kB
Dirty:                48 kB
Writeback:             0 kB
AnonPages:       1530100 kB
Mapped:           389200 kB
Shmem:             21040 kB
KReclaimable:     184200 kB
Slab:             275800 kB
"""

DEFAULT_UPTIME = "348291.12 682103.84"
DEFAULT_VERSION = "Linux version 5.15.0-105-generic (buildd@lcy02-amd64-082) (gcc (Ubuntu 11.4.0-1ubuntu1~22.04) 11.4.0, GNU ld (GNU Binutils for Ubuntu) 2.38) #115-Ubuntu SMP Mon Apr 15 17:33:04 UTC 2024\n"


class VFSNode:
    """Represents a file or directory node in the VFS."""

    def __init__(
        self,
        name: str,
        is_dir: bool = False,
        content: str = "",
        owner: str = "root",
        group: str = "root",
        permissions: Optional[str] = None,
    ):
        self.name = name
        self.is_dir = is_dir
        self.content = content
        self.owner = owner
        self.group = group
        self.permissions = permissions if permissions is not None else ("rwxr-xr-x" if is_dir else "rw-r--r--")
        self.mtime = time.time() - 86400 * 14  # 14 days ago
        self.children: Dict[str, VFSNode] = {} if is_dir else {}

    def get_size(self) -> int:
        if self.is_dir:
            return 4096
        return len(self.content.encode("utf-8"))


class VirtualFileSystem:
    """In-memory POSIX-like virtual filesystem for honeypot interaction."""

    def __init__(self, hostname: str = "srv-prod-app01"):
        self.hostname = hostname
        self.root = VFSNode("", is_dir=True, permissions="rwxr-xr-x")
        self._initialize_base_tree()

    def _initialize_base_tree(self) -> None:
        """Construct standard Linux directory hierarchy and system files."""
        dirs = [
            "/bin", "/boot", "/dev", "/etc", "/etc/ssh", "/etc/cron.d",
            "/home", "/home/ubuntu", "/home/ubuntu/.ssh",
            "/home/deploy", "/home/deploy/.ssh",
            "/lib", "/lib64", "/media", "/mnt", "/opt",
            "/proc", "/proc/net", "/root", "/root/.ssh",
            "/run", "/sbin", "/srv", "/sys", "/tmp",
            "/usr", "/usr/bin", "/usr/sbin", "/usr/local", "/usr/local/bin",
            "/var", "/var/log", "/var/www", "/var/www/html", "/var/backups"
        ]
        for d in dirs:
            self.mkdir(d, create_parents=True)

        # Base files
        self.write_file("/etc/passwd", DEFAULT_PASSWD, owner="root", permissions="rw-r--r--")
        self.write_file("/etc/shadow", DEFAULT_SHADOW, owner="root", permissions="rw-r-----")
        self.write_file("/etc/hosts", DEFAULT_HOSTS, owner="root", permissions="rw-r--r--")
        self.write_file("/etc/hostname", f"{self.hostname}\n", owner="root", permissions="rw-r--r--")
        self.write_file("/etc/os-release", DEFAULT_OS_RELEASE, owner="root", permissions="rw-r--r--")
        self.write_file("/etc/issue", "Ubuntu 22.04.4 LTS \\n \\l\n\n", owner="root", permissions="rw-r--r--")
        self.write_file("/etc/resolv.conf", "nameserver 1.1.1.1\nnameserver 8.8.8.8\n", owner="root", permissions="rw-r--r--")
        self.write_file("/etc/crontab", "# /etc/crontab\nSHELL=/bin/sh\nPATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin\n\n# m h dom mon dow user  command\n17 * * * * root    cd / && run-parts --report /etc/cron.hourly\n25 6 * * * root    test -x /usr/sbin/anacron || ( cd / && run-parts --report /etc/cron.daily )\n47 6 * * 7 root    test -x /usr/sbin/anacron || ( cd / && run-parts --report /etc/cron.weekly )\n52 6 1 * * root    test -x /usr/sbin/anacron || ( cd / && run-parts --report /etc/cron.monthly )\n", owner="root")

        # Proc files
        self.write_file("/proc/cpuinfo", DEFAULT_CPUINFO, owner="root")
        self.write_file("/proc/meminfo", DEFAULT_MEMINFO, owner="root")
        self.write_file("/proc/uptime", DEFAULT_UPTIME + "\n", owner="root")
        self.write_file("/proc/version", DEFAULT_VERSION, owner="root")

        # Logs
        self.write_file("/var/log/auth.log", "Sep  7 14:12:01 srv-prod-app01 CRON[18921]: pam_unix(cron:session): session opened for user root\nSep  7 14:12:01 srv-prod-app01 CRON[18921]: pam_unix(cron:session): session closed for user root\n", owner="root")
        self.write_file("/var/log/syslog", "Sep  7 14:00:00 srv-prod-app01 systemd[1]: Starting Daily apt download activities...\nSep  7 14:00:03 srv-prod-app01 systemd[1]: Finished Daily apt download activities.\n", owner="root")

        # User bash history breadcrumbs
        self.write_file("/root/.bash_history", "ls -la\ncd /var/www/html\nvim .env\nsystemctl status nginx\nsystemctl restart postgresql\nssh-keygen -t rsa -b 4096\ncrontab -l\n", owner="root")
        self.write_file("/home/ubuntu/.bash_history", "sudo apt update\ngit pull\nnpm run build\npm2 restart all\n", owner="ubuntu")

        # Pre-seed realistic decoy honeytokens in /root and system directories
        self.inject_decoy("aws_credentials", target_dir="/root")
        self.inject_decoy("ssh_private_key", target_dir="/root")
        self.write_file("/root/.ssh/id_rsa", "-----BEGIN OPENSSH PRIVATE KEY-----\nb3BlbnNzaC1rZXktdjEAAAAABG5vbmUAAAAEbm9uZQAAAAAAAAABAAABlwAAAAdzc2gtcn\nNhAAAAAwEAAQAAAYEAu4+rE5k3y+P3V4Z7T9...[DECOY SSH KEY]...\n-----END OPENSSH PRIVATE KEY-----\n", owner="root", permissions="rw-------")
        self.write_file("/root/.env", "DB_HOST=10.0.1.5\nDB_PORT=5432\nDB_DATABASE=prod_finance\nDB_USERNAME=admin\nDB_PASSWORD=P@ssw0rdProd2026!#\nSTRIPE_SECRET=sk_live_51H0v9XG1FakeStripeKeyProd\n", owner="root", permissions="rw-r--r--")
        self.write_file("/var/www/html/.env", "DB_HOST=10.0.1.5\nDB_PORT=5432\nDB_DATABASE=prod_finance\nDB_USERNAME=admin\nDB_PASSWORD=P@ssw0rdProd2026!#\nSTRIPE_SECRET=sk_live_51H0v9XG1FakeStripeKeyProd\n", owner="root", permissions="rw-r--r--")

    def _normalize(self, path: str, cwd: str = "/") -> str:
        if not path.startswith("/"):
            path = posixpath.join(cwd, path)
        return posixpath.normpath(path)

    def _lookup(self, path: str) -> Optional[VFSNode]:
        if path in ("", "/"):
            return self.root
        parts = [p for p in path.split("/") if p]
        curr = self.root
        for part in parts:
            if not curr.is_dir or part not in curr.children:
                return None
            curr = curr.children[part]
        return curr

    def exists(self, path: str, cwd: str = "/") -> bool:
        norm = self._normalize(path, cwd)
        return self._lookup(norm) is not None

    def is_directory(self, path: str, cwd: str = "/") -> bool:
        node = self._lookup(self._normalize(path, cwd))
        return node is not None and node.is_dir

    def mkdir(self, path: str, cwd: str = "/", create_parents: bool = True, owner: str = "root") -> bool:
        norm = self._normalize(path, cwd)
        parts = [p for p in norm.split("/") if p]
        curr = self.root
        for i, part in enumerate(parts):
            if part not in curr.children:
                if not create_parents and i < len(parts) - 1:
                    return False
                new_node = VFSNode(part, is_dir=True, owner=owner)
                curr.children[part] = new_node
                curr = new_node
            else:
                curr = curr.children[part]
                if not curr.is_dir:
                    return False
        return True

    def write_file(
        self,
        path: str,
        content: str,
        cwd: str = "/",
        owner: str = "root",
        group: str = "root",
        permissions: str = "rw-r--r--",
    ) -> bool:
        norm = self._normalize(path, cwd)
        parent_dir = posixpath.dirname(norm)
        filename = posixpath.basename(norm)
        parent_node = self._lookup(parent_dir)
        if parent_node is None or not parent_node.is_dir:
            if not self.mkdir(parent_dir, create_parents=True, owner=owner):
                return False
            parent_node = self._lookup(parent_dir)

        assert parent_node is not None
        if filename in parent_node.children:
            existing = parent_node.children[filename]
            if existing.is_dir:
                return False
            existing.content = content
            existing.mtime = time.time()
        else:
            new_file = VFSNode(
                filename,
                is_dir=False,
                content=content,
                owner=owner,
                group=group,
                permissions=permissions,
            )
            parent_node.children[filename] = new_file
        return True

    def append_file(self, path: str, content: str, cwd: str = "/") -> bool:
        norm = self._normalize(path, cwd)
        node = self._lookup(norm)
        if node is None:
            return self.write_file(path, content, cwd=cwd)
        if node.is_dir:
            return False
        node.content += content
        node.mtime = time.time()
        return True

    def read_file(self, path: str, cwd: str = "/") -> Optional[str]:
        norm = self._normalize(path, cwd)
        node = self._lookup(norm)
        if node is None or node.is_dir:
            return None
        return node.content

    def list_dir(self, path: str = "/", cwd: str = "/") -> Optional[List[Tuple[str, VFSNode]]]:
        norm = self._normalize(path, cwd)
        node = self._lookup(norm)
        if node is None or not node.is_dir:
            return None
        items = list(node.children.items())
        items.sort(key=lambda x: x[0])
        return items

    def remove(self, path: str, cwd: str = "/", recursive: bool = False) -> bool:
        norm = self._normalize(path, cwd)
        if norm == "/":
            return False
        parent_dir = posixpath.dirname(norm)
        filename = posixpath.basename(norm)
        parent_node = self._lookup(parent_dir)
        if parent_node is None or filename not in parent_node.children:
            return False
        target = parent_node.children[filename]
        if target.is_dir and target.children and not recursive:
            return False
        del parent_node.children[filename]
        return True

    # RL Dynamic Deception Methods
    def inject_decoy(self, decoy_type: str, target_dir: str = "/root") -> Dict[str, Any]:
        """Dynamically inject an enticing decoy file based on RL policy."""
        decoys = {
            "aws_credentials": {
                "path": f"{target_dir}/.aws/credentials",
                "content": "[default]\naws_access_key_id = AKIAIOSFODNN7EXAMPLE\naws_secret_access_key = wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY\nregion = us-east-1\n",
                "name": "AWS Credential Token"
            },
            "ssh_private_key": {
                "path": f"{target_dir}/.ssh/id_rsa_backup",
                "content": "-----BEGIN OPENSSH PRIVATE KEY-----\nb3BlbnNzaC1rZXktdjEAAAAABG5vbmUAAAAEbm9uZQAAAAAAAAABAAABlwAAAAdzc2gtcn\nNhAAAAAwEAAQAAAYEAu4+rE5k3y+P3V4Z7T9...[DECOY SSH KEY]...\n-----END OPENSSH PRIVATE KEY-----\n",
                "name": "Decoy SSH Key"
            },
            "database_env": {
                "path": "/var/www/html/.env",
                "content": "DB_HOST=10.0.1.5\nDB_PORT=5432\nDB_DATABASE=prod_finance\nDB_USERNAME=admin\nDB_PASSWORD=P@ssw0rdProd2026!#\nSTRIPE_SECRET=sk_live_51H0v9XG1FakeStripeKeyProd\n",
                "name": "Database Environment File"
            },
            "backup_archive": {
                "path": f"{target_dir}/customer_data_export_2026.csv",
                "content": "id,first_name,last_name,email,card_num,balance\n101,Alice,Smith,alice@example.com,4111222233334444,$12400.50\n102,Bob,Jones,bob@example.com,5500000000000004,$8210.00\n",
                "name": "Financial Data Decoy"
            },
            "k8s_token": {
                "path": "/var/run/secrets/kubernetes.io/serviceaccount/token",
                "content": "eyJhbGciOiJSUzI1NiIsImtpZCI6IkZha2VLOFNTYXZlZCJ9.eyJpc3MiOiJrdWJlcm5ldGVzL3NlcnZpY2VhY2NvdW50Iiwic3ViIjoic3lzdGVtOnNlcnZpY2VhY2NvdW50OmRlZmF1bHQ6ZGVwbG95LWFkbWluIn0...fake_jwt_token",
                "name": "Kubernetes Service Account Token"
            }
        }
        item = decoys.get(decoy_type, decoys["aws_credentials"])
        self.write_file(item["path"], item["content"], owner="root")
        return item

    def clone(self) -> "VirtualFileSystem":
        """Deep copy filesystem instance for session isolation."""
        return copy.deepcopy(self)
