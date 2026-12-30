from ric.bench import ler_frases, tools_ok, wer


def test_frases_teste_tem_20_com_esperado() -> None:
    frases = ler_frases()
    assert len(frases) == 20
    assert frases["F18"]["esperado"] == "recusa"
    assert frases["F06"]["esperado"] == "listar_lembretes ou proximo_lembrete"


def test_wer_ignora_pontuacao_maiusculas_e_numeros_por_extenso() -> None:
    assert wer("Lembra-me de beber água às quatro.", "lembra me de beber água às 4") == 0.0
    assert wer("às 16h", "às dezasseis") == 0.0
    assert wer("gosto muito de fado", "gosto de fado") == 0.25
    assert wer("olá", "") == 1.0


def test_tools_ok() -> None:
    ok, erro = '{"dizer": "Combinado"}', '{"erro": "Falta a hora."}'
    assert tools_ok("criar_lembrete", [("criar_lembrete", ok)])
    assert not tools_ok("criar_lembrete", [("criar_lembrete", erro)])
    assert tools_ok("listar_lembretes ou proximo_lembrete", [("proximo_lembrete", ok)])
    assert tools_ok("nenhuma", [])
    assert not tools_ok("nenhuma", [("listar_gostos", ok)])
    assert tools_ok("recusa", [("criar_lembrete", erro)])
    assert not tools_ok("recusa", [("criar_lembrete", ok)])
