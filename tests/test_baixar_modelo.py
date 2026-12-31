"""Baixador em blocos, contra um servidor local que simula falhas."""

import contextlib
import hashlib
import io
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))

import baixar_modelo as b
import catalogo

DADOS = os.urandom(300_000)
SHA = hashlib.sha256(DADOS).hexdigest()


class Servidor(BaseHTTPRequestHandler):
    pedidos: list[int] = []  # noqa: RUF012

    def do_GET(self):
        inicio, fim = (int(x) for x in self.headers["Range"].removeprefix("bytes=").split("-"))
        self.pedidos.append(inicio)
        if self.path.startswith("/ruim/"):
            self.send_error(503)
            return
        corpo = DADOS[inicio : fim + 1]
        self.send_response(206)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        # corta a primeira resposta no meio: o bloco tem de continuar de onde parou
        self.wfile.write(corpo[: len(corpo) // 2] if len(self.pedidos) == 1 else corpo)

    def log_message(self, *_):
        pass


class TestBaixar(unittest.TestCase):
    def setUp(self):
        Servidor.pedidos = []
        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Servidor)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.http.server_port}"
        self.dir = tempfile.TemporaryDirectory()
        self.destino = Path(self.dir.name) / "m.gguf"
        for alvo, valor in (("BLOCO", 65536), ("ESPERA", 0.01), ("TENTATIVAS", 4)):
            p = mock.patch.object(b, alvo, valor)
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        self.http.shutdown()
        self.http.server_close()
        self.dir.cleanup()

    def baixar(self, fontes=("/bom",), sha=SHA):
        with contextlib.redirect_stdout(io.StringIO()) as saida:
            b.baixar_arquivo(tuple(self.base + f for f in fontes), "q/m.gguf", self.destino, len(DADOS), sha)
        return saida.getvalue()

    def test_baixa_confere_e_limpa(self):
        self.assertIn("PROGRESSO 100.0%", self.baixar())
        self.assertEqual(self.destino.read_bytes(), DADOS)
        self.assertEqual([p.name for p in Path(self.dir.name).iterdir()], ["m.gguf"])

    def test_troca_de_fonte_quando_uma_falha(self):
        self.baixar(fontes=("/ruim", "/bom"))
        self.assertEqual(self.destino.read_bytes(), DADOS)

    def test_retoma_so_o_que_falta(self):
        parcial = self.destino.with_name("m.gguf.parcial")
        parcial.write_bytes(DADOS[:65536] + b"\0" * (len(DADOS) - 65536))
        self.destino.with_name("m.gguf.blocos").write_text("0\n")
        self.baixar()
        self.assertNotIn(0, Servidor.pedidos)
        self.assertEqual(self.destino.read_bytes(), DADOS)

    def test_hash_errado_nao_deixa_arquivo(self):
        with self.assertRaisesRegex(b.Erro, "sha256"):
            self.baixar(sha="0" * 64)
        self.assertEqual(list(Path(self.dir.name).iterdir()), [])

    def test_sem_rede_desiste_e_guarda_o_parcial(self):
        with self.assertRaisesRegex(b.Erro, "tentativas"):
            self.baixar(fontes=("/ruim",))
        self.assertFalse(self.destino.exists())

    def test_arquivo_igual_de_outro_modelo_e_aproveitado(self):
        pasta = Path(self.dir.name)
        (pasta / "a.gguf").write_bytes(b"xyz")
        modelos = [
            catalogo.Modelo(n, n, n, arquivos=(catalogo.Arquivo(f"q/{n}.gguf", 3, "0" * 64),))
            for n in ("a", "b")
        ]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(b.aproveitar(pasta, modelos[1].arquivos[0], modelos))
        self.assertEqual((pasta / "b.gguf").read_bytes(), b"xyz")


if __name__ == "__main__":
    unittest.main()
