"""Lista de motores e modelos que o painel oferece em cada máquina (ADR 0016)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))

import diagnostico as d

OFICIAL = d.catalogo.carregar(Path("/nao/existe"))


def maquina(ram, placas, livre=200.0):
    return d.Maquina("CPU de teste", 16, True, ram, livre, "Linux", placas)


def radeon(vram, gtt):
    return d.Placa("amd", "AMD Radeon (gfx1103)", vram_gib=vram, gtt_gib=gtt, gfx="gfx1103")


RTX_4050 = d.Placa("nvidia", "RTX 4050", vram_gib=6.0, cuda=8.9, driver="620.70.10")


class TestOpcoes(unittest.TestCase):
    def por_modelo(self, m):
        return {o.modelo: o for o in d.opcoes(m, OFICIAL)}

    def test_780m_com_um_recomendado(self):
        lista = d.opcoes(maquina(25.2, [radeon(6.0, 12.6)]), OFICIAL)
        self.assertEqual([o.modelo for o in lista if o.recomendado], ["UD-IQ3_XXS"])
        self.assertTrue(all(o.motor == "llamacpp" for o in lista))
        self.assertEqual(len(lista), len(d.catalogo.carregar(Path("/nao/existe"))))

    def test_situacao_pela_memoria_que_a_placa_alcanca(self):
        o = self.por_modelo(maquina(25.2, [radeon(6.0, 12.6)]))
        self.assertEqual(o["UD-IQ2_XS"].situacao, "cabe")
        self.assertEqual(o["UD-IQ3_XXS"].situacao, "apertado")
        self.assertEqual(o["UD-Q4_K_XL"].situacao, "não cabe")

    def test_memoria_total_limita_mesmo_com_gtt_grande(self):
        # 16 GiB no total: a placa alcança 14, mas o sistema também precisa de memória
        o = self.por_modelo(maquina(15.5, [radeon(0.5, 14.0)]))
        self.assertEqual(o["UD-IQ3_XXS"].situacao, "não cabe")

    def test_nvidia_oferece_strata_primeiro(self):
        lista = d.opcoes(maquina(31, [RTX_4050]), OFICIAL)
        self.assertEqual((lista[0].motor, lista[0].modelo, lista[0].recomendado), ("strata", "Compact", True))
        self.assertEqual(sum(o.recomendado for o in lista), 1)

    def test_sem_placa_usa_so_a_ram(self):
        o = self.por_modelo(maquina(31, []))
        self.assertEqual(o["UD-IQ3_XXS"].situacao, "cabe")

    def test_pouca_memoria_nao_recomenda_nada(self):
        lista = d.opcoes(maquina(8, []), OFICIAL)
        self.assertFalse(any(o.recomendado for o in lista))
        self.assertTrue(all(o.situacao == "não cabe" for o in lista))

    def test_download_em_gib(self):
        o = self.por_modelo(maquina(25.2, [radeon(6.0, 12.6)]))
        self.assertAlmostEqual(o["UD-IQ3_XXS"].baixar_gib, 26.8, delta=0.1)


if __name__ == "__main__":
    unittest.main()
