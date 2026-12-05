"""Escritório local: estado dos agentes, escape de dados e segurança HTTP."""
import datetime as dt
import http.client
import os
import stat
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from avs import office  # noqa: E402

NOW = dt.datetime(2026, 12, 5, 12, tzinfo=dt.UTC)
AGENTS = [
    {"id": "a1", "name": "CEO", "role": "ceo", "title": "Chief", "adapterType": "claude_local", "status": "paused",
     "lifecycleError": "Execution configuration check failed"},
    {"id": "a2", "name": "<script>alert(1)</script>", "role": "pm", "adapterType": "process", "status": "idle"},
    {"id": "a3", "name": "Conciliador", "role": "general", "adapterType": "process", "status": "idle"},
]
ISSUES = [{"id": "i1", "identifier": "AUT-7", "title": "Conciliar <b>dez</b>", "status": "in_progress"}]
RUNS = [{"agentId": "a3", "status": "running", "contextIssueId": "i1", "startedAt": "2026-12-05T11:59:30Z"},
        {"agentId": "a2", "status": "failed", "startedAt": "2026-12-05T11:00:00Z"}]


def snap(_cid=None):
    return {"at": NOW, "agents": AGENTS, "runs": RUNS, "issues": ISSUES, "error": None,
            "pending": [{"id": 4, "action": "publicacao_de_conteudo", "reason": "<img src=x>", "target": "site"}]}


class Estado(unittest.TestCase):
    def test_estados(self):
        issues = {i["id"]: i for i in ISSUES}
        self.assertEqual(office.agent_state(AGENTS[2], RUNS, issues), ("work", "trabalhando em AUT-7"))
        self.assertEqual(office.agent_state(AGENTS[0], RUNS, issues)[0], "wait")
        self.assertEqual(office.agent_state(AGENTS[1], RUNS, issues)[0], "fail")
        self.assertEqual(office.agent_state({"id": "x", "status": "paused"}, [], {})[0], "off")
        self.assertEqual(office.agent_state({"id": "x", "status": "idle"}, [], {})[0], "idle")
        verificando = {"id": "x", "status": "idle", "lifecycleState": "verifying"}
        self.assertEqual(office.agent_state(verificando, [], {})[0], "wait")

    def test_render_escapa_tudo(self):
        page = office.render(snap(), "Empresa <i>")
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn("<img src=x>", page)
        self.assertNotIn("<b>dez</b>", page)
        self.assertIn("approve 4 --by presidente", page)
        self.assertIn("Produtos e geral", page)
        self.assertNotIn("<script", page.replace("&lt;script", ""))

    def test_erro_vira_aviso(self):
        s = snap()
        s.update(error="fetch failed", agents=[], runs=[], issues=[])
        self.assertIn("Não consegui ler o Paperclip", office.render(s, "X"))


class Token(unittest.TestCase):
    def test_arquivo_privado_e_estavel(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "office.token"
            t1 = office.load_token(p)
            self.assertGreaterEqual(len(t1), 32)
            self.assertEqual(stat.S_IMODE(os.stat(p).st_mode), 0o600)
            self.assertEqual(office.load_token(p), t1)
            p.write_text("curto")
            self.assertNotEqual(office.load_token(p), "curto")


class Http(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.token = "t" * 40
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), office.make_handler("x", 0, "c", "Empresa", snap))
        cls.port = cls.srv.server_address[1]
        cls.srv.RequestHandlerClass = office.make_handler(cls.token, cls.port, "c", "Empresa", snap)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def get(self, path, host=None, cookie=None, method="GET"):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {"Host": host or f"127.0.0.1:{self.port}"}
        if cookie:
            headers["Cookie"] = cookie
        c.request(method, path, headers=headers)
        r = c.getresponse()
        body = r.read().decode()
        c.close()
        return r, body

    def test_host_estranho_recusado(self):
        self.assertEqual(self.get("/", host="evil.example:80")[0].status, 421)

    def test_sem_token(self):
        self.assertEqual(self.get("/")[0].status, 401)

    def test_token_errado(self):
        self.assertEqual(self.get("/?t=errado")[0].status, 401)
        self.assertEqual(self.get("/", cookie="avs_office=errado")[0].status, 401)

    def test_fluxo_com_token(self):
        r, _ = self.get(f"/?t={self.token}")
        self.assertEqual(r.status, 303)
        cookie = r.getheader("Set-Cookie")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)
        r, body = self.get("/", cookie=f"avs_office={self.token}")
        self.assertEqual(r.status, 200)
        self.assertIn("default-src 'none'", r.getheader("Content-Security-Policy"))
        self.assertNotIn("script-src", r.getheader("Content-Security-Policy"))
        self.assertIn("trabalhando em AUT-7", body)

    def test_somente_leitura(self):
        self.assertEqual(self.get("/", cookie=f"avs_office={self.token}", method="POST")[0].status, 405)


if __name__ == "__main__":
    unittest.main()
