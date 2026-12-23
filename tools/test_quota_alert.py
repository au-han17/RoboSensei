"""Checks tools/quota_alert.sh against a local TLS mail server. No real account or address is used.

Run: python3 tools/test_quota_alert.py
"""

import base64
import json
import os
from pathlib import Path
import signal
import socketserver
import ssl
import subprocess
import tempfile
import threading
import time
import unittest

SCRIPT = Path(__file__).with_name("quota_alert.sh")
PASSWORD = 'p$a "s\\s` word#1'
RESET = 1_900_000_000


class MailServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    delay = 0.0

    def __init__(self, cert, key):
        super().__init__(("localhost", 0), MailHandler)
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.load_cert_chain(cert, key)
        self.mails = []

    def handle_error(self, request, client_address):
        pass


class MailHandler(socketserver.StreamRequestHandler):
    def setup(self):
        self.request = self.server.context.wrap_socket(self.request, server_side=True)
        super().setup()

    def say(self, text):
        self.wfile.write(text.encode() + b"\r\n")

    def hear(self):
        return self.rfile.readline().decode().rstrip("\r\n")

    def handle(self):
        mail = {"rcpt": []}
        self.say("220 test")
        while line := self.hear():
            verb = line.upper()
            if verb.startswith("EHLO"):
                self.say("250-test\r\n250 AUTH PLAIN")
            elif verb.startswith("AUTH PLAIN"):
                token = line[11:]
                if not token:
                    self.say("334 ")
                    token = self.hear()
                mail["login"] = base64.b64decode(token).decode().split("\0")[1:]
                self.say("235 ok")
            elif verb.startswith("RCPT"):
                mail["rcpt"].append(line.split("<")[1].split(">")[0])
                self.say("250 ok")
            elif verb == "DATA":
                self.say("354 go")
                body = []
                while (text := self.hear()) != ".":
                    body.append(text)
                time.sleep(self.server.delay)
                mail["body"] = "\n".join(body)
                self.server.mails.append(mail)
                self.say("250 ok")
            elif verb == "QUIT":
                self.say("221 bye")
                return
            else:
                self.say("250 ok")


class QuotaAlertTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        cert, key = self.home / "cert.pem", self.home / "key.pem"
        subprocess.run(
            ["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes"]
            + ["-days", "1", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost"]
            + ["-keyout", key, "-out", cert],
            check=True,
            capture_output=True,
        )
        self.server = MailServer(cert, key)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.env = {"HOME": str(self.home), "PATH": os.environ["PATH"], "CURL_CA_BUNDLE": str(cert)}
        self.cache = self.home / ".cache/robosensei"
        self.config = self.home / ".config/robosensei/alert.env"
        self.config.parent.mkdir(parents=True)
        self.write_config(self.server.server_address[1])

    def write_config(self, port, mode=0o600):
        self.config.write_text(
            f"ALERT_TO=reader@example.com\nSMTP_URL=smtps://localhost:{port}\n"
            f"SMTP_FROM=sender@example.com\nSMTP_PASSWORD={PASSWORD}\n"
        )
        self.config.chmod(mode)

    def start(self, **windows):
        limits = {k: {"used_percentage": used, "resets_at": reset} for k, (used, reset) in windows.items()}
        process = subprocess.Popen(
            [SCRIPT], env=self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, start_new_session=True
        )
        process.stdin.write(json.dumps({"version": "test", "rate_limits": limits} if limits else {"version": "test"}))
        process.stdin.close()
        return process

    def line(self, **windows):
        with self.start(**windows) as process:
            return process.stdout.read().strip()

    def expect_mails(self, count):
        deadline = time.time() + 10
        while len(self.server.mails) < count and time.time() < deadline:
            time.sleep(0.05)
        time.sleep(0.7)  # Long enough for a wrong extra email to arrive.
        self.assertEqual(len(self.server.mails), count)

    def test_one_email_per_window_per_reset(self):
        self.assertEqual(self.line(five_hour=(94, RESET), seven_day=(41.2, RESET)), "5h 94% · 7d 41%")
        self.line(five_hour=(94.9, RESET))
        self.expect_mails(0)
        self.line(five_hour=(95, RESET))
        self.expect_mails(1)
        self.line(five_hour=(99, RESET))
        self.line(five_hour=(99, RESET + 1))
        self.expect_mails(1)
        self.line(five_hour=(96, RESET + 5 * 3600))
        self.expect_mails(2)
        self.line(seven_day=(97, RESET))
        self.expect_mails(3)

    def test_email_content_and_login(self):
        self.line(seven_day=(95.5, RESET))
        self.expect_mails(1)
        mail = self.server.mails[0]
        self.assertEqual(mail["rcpt"], ["reader@example.com"])
        self.assertEqual(mail["login"], ["sender@example.com", PASSWORD])
        self.assertIn("Subject: Claude usage alert: weekly window at 95%", mail["body"])
        self.assertIn("It resets at ", mail["body"])
        written = "".join(p.read_text() for p in self.cache.iterdir())
        self.assertNotIn(PASSWORD, written)
        self.assertNotIn("example.com", written)

    def test_both_windows_and_parallel_sessions(self):
        for process in [self.start(five_hour=(95, RESET), seven_day=(98, RESET)) for _ in range(6)]:
            with process:
                process.stdout.read()
        self.expect_mails(2)

    def test_email_survives_cancellation(self):
        self.server.delay = 1.5
        process = self.start(five_hour=(95, RESET))
        process.stdout.read()
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
        process.stdout.close()
        self.expect_mails(1)

    def test_nothing_is_sent_without_a_private_config(self):
        self.write_config(self.server.server_address[1], mode=0o644)
        self.assertIn("not mode 600", self.line(five_hour=(99, RESET)))
        self.config.unlink()
        self.assertEqual(self.line(five_hour=(99, RESET)), "5h 99% · alert off: no alert.env")
        self.assertIn("no quota data", self.line())
        self.expect_mails(0)

    def test_failed_email_is_shown_and_retried(self):
        self.write_config(1)
        self.line(five_hour=(95, RESET))
        failed = self.cache / "send_failed"
        deadline = time.time() + 10
        while not failed.exists() and time.time() < deadline:
            time.sleep(0.05)
        self.assertRegex(failed.read_text(), r"five_hour: curl exit 7")
        self.write_config(self.server.server_address[1])
        self.assertIn("alert email failed", self.line(five_hour=(95, RESET)))
        self.expect_mails(0)
        os.utime(failed, (time.time() - 400,) * 2)
        self.line(five_hour=(95, RESET))
        self.expect_mails(1)
        self.assertEqual(self.line(five_hour=(95, RESET)), "5h 95%")


if __name__ == "__main__":
    unittest.main()
