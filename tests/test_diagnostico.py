import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))

import diagnostico as d


def maquina(ram, placas, livre=200.0):
    return d.Maquina("CPU de teste", 16, True, ram, livre, "Linux", placas)


def radeon_780m(vram=0.5, gtt=15.3):
    return d.Placa("amd", "AMD Radeon (gfx1103)", vram_gib=vram, gtt_gib=gtt, gfx="gfx1103")


RTX_4050 = d.Placa("nvidia", "RTX 4050", vram_gib=6.0, cuda=8.9, driver="620.70.10")


class TestDiagnostico(unittest.TestCase):
    def test_rtx_4050_usa_o_kit(self):
        r = d.recomendar(maquina(31, [d.Placa("intel", "Intel"), RTX_4050]))
        self.assertIn("Strata", r.recomendado)
        self.assertEqual(r.passos, ["bash instalar.sh tudo"])
        self.assertTrue(any("Basalt-Ada" in a for a in r.alternativas))
        self.assertTrue(any("vLLM" in e for e in r.evitar))

    def test_rtx_50_sugere_basalt_e_driver_antigo_avisa(self):
        rtx = d.Placa("nvidia", "RTX 5070", vram_gib=12.0, cuda=12.0, driver="550.1")
        r = d.recomendar(maquina(31, [rtx]))
        self.assertTrue(any(a.startswith("Basalt:") for a in r.alternativas))
        self.assertTrue(any("580.65" in a for a in r.atencao))

    def test_780m_com_32_gb(self):
        r = d.recomendar(maquina(30.6, [radeon_780m()]))
        self.assertEqual(r.recomendado, "llama.cpp com Vulkan, modelo UD-IQ3_XXS")
        self.assertTrue(any("ttm.pages_limit=5242880" in a for a in r.atencao))

    def test_780m_com_64_gb_e_gtt_grande(self):
        r = d.recomendar(maquina(61, [radeon_780m(gtt=48)]))
        self.assertIn("UD-Q4_K_XL", r.recomendado)
        self.assertFalse(any("ttm.pages_limit" in a for a in r.atencao))

    def test_reserva_grande_na_bios_conta_como_memoria(self):
        r = d.recomendar(maquina(15.4, [radeon_780m(vram=16, gtt=7.7)]))
        self.assertIn("UD-IQ3_XXS", r.recomendado)
        self.assertTrue(any("BIOS" in a for a in r.atencao))

    def test_sem_placa_e_pouca_memoria(self):
        r = d.recomendar(maquina(8, []))
        self.assertIn("modelo menor", r.recomendado)
        self.assertEqual(r.passos, [])

    def test_pouco_disco(self):
        r = d.recomendar(maquina(30.6, [radeon_780m()], livre=10))
        self.assertTrue(any(a.startswith("Disco") for a in r.atencao))

    def test_nome_gfx(self):
        self.assertEqual(d.nome_gfx(110003), "gfx1103")
        self.assertEqual(d.nome_gfx(90012), "gfx90c")

    def test_le_placa_amd_do_sys(self):
        with tempfile.TemporaryDirectory() as pasta:
            dev = Path(pasta) / "class/drm/card0/device"
            dev.mkdir(parents=True)
            (Path(pasta) / "class/drm/card0-eDP-1").mkdir()
            (dev / "vendor").write_text("0x1002\n")
            (dev / "device").write_text("0x1900\n")
            (dev / "mem_info_gtt_total").write_text(str(16 * 2**30))
            placas = d.placas_do_sistema(Path(pasta), nvidia=[])
        self.assertEqual([(p.gfx, p.gtt_gib) for p in placas], [("gfx1103", 16.0)])

    def test_texto_tem_as_secoes(self):
        m = maquina(30.6, [radeon_780m()])
        saida = d.texto(m, d.recomendar(m))
        for titulo in ("O QUE ENCONTREI", "RECOMENDAÇÃO", "PRÓXIMO PASSO", "ATENÇÃO"):
            self.assertIn(titulo, saida)


if __name__ == "__main__":
    unittest.main()
