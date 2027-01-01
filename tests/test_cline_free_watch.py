import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ferramentas"))
import cline_free_watch as watch


class Parar(Exception):
    pass


class ClineFreeWatchTest(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.banco = str(Path(pasta.name) / "quests.db")
        with sqlite3.connect(self.banco) as c:
            c.execute("create table quests (seq integer, status text, to_who text, holder text)")
            c.execute("create table quest_events (seq integer, at text, event text, note text)")
        mock.patch.object(watch, "BANCO", self.banco).start()
        self.addCleanup(mock.patch.stopall)

    def missao(self, seq, status, to, holder=None, event="post", note=""):
        with sqlite3.connect(self.banco) as c:
            c.execute("insert into quests values (?, ?, ?, ?)", (seq, status, to, holder))
            c.execute("insert into quest_events values (?, '1', ?, ?)", (seq, event, note))

    def rodar_uma_volta(self, tem_cota):
        with mock.patch.object(watch, "cota", return_value=(tem_cota, "429")), \
                mock.patch.object(watch.subprocess, "run") as run, \
                mock.patch.object(watch.time, "sleep", side_effect=Parar) as sleep, \
                mock.patch.object(sys, "argv", ["cline-free-watch"]):
            run.return_value.returncode = 0
            with self.assertRaises(Parar):
                watch.main()
        return [c.args[0] for c in run.call_args_list], sleep.call_args.args[0]

    def test_sem_cota_nao_pega_missao(self):
        self.missao(1, "open", "cline,cline-free")
        self.assertEqual(self.rodar_uma_volta(False), ([], watch.ESPERA))

    def test_com_cota_pega_uma(self):
        self.missao(1, "open", "cline,cline-free")
        comandos, _ = self.rodar_uma_volta(True)
        self.assertEqual(comandos, [["cognoia", "quest", "run", "--to", "cline-free", "--once"]])

    def test_so_conta_missao_dele(self):
        self.missao(1, "open", "cline-free-2,cline")
        self.assertFalse(watch.ha_missao())
        self.missao(2, "claimed", "cline", "cline-free", "reject")
        self.assertTrue(watch.ha_missao())

    def test_reabre_so_a_que_bloqueou_por_cota(self):
        self.missao(1, "blocked", "cline-free", "cline-free", "block", "error: Rate limit exceeded: free")
        self.missao(2, "blocked", "cline-free", "cline-free", "block", "depende de outra")
        with mock.patch.object(watch.subprocess, "run") as run:
            watch.devolver_sem_cota()
        self.assertEqual([c.args[0][3] for c in run.call_args_list], ["Q-1"])


if __name__ == "__main__":
    unittest.main()
