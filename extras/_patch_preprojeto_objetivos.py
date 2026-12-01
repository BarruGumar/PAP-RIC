"""Patch pré-projeto: objetivos específicos + datas de início das etapas."""
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from docx import Document

SRC = Path(r"C:\Users\pedro\Downloads\PAP-pre_projeto-Pedro_Clemente_26-27.docx")
stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
backup = SRC.with_name(f"{SRC.stem}.BACKUP-{stamp}{SRC.suffix}")

DESCRICAO = """O RIC (Robô Interativo Companheiro; em inglês, Robotic Interactive Companion) é um protótipo de companheiro digital de apoio, sobretudo a idosos. Ajuda a lembrar medicamentos, consultas e rotinas, e faz companhia: conversar, contar histórias e tocar música. A prioridade é a interação, a privacidade e o reaproveitamento de hardware.
Nesta PAP o RIC tem um corpo mínimo parado: estrutura tipo companheiro animal, sem motores. A cabeça é um ecrã touch com o rosto do RIC; o tronco é suporte fixo reaproveitado. Locomoção e braços ficam de fora deste trabalho.
A voz (síntese e reconhecimento de fala) é a forma principal de uso, em português de Portugal. A pessoa fala com naturalidade e o RIC interpreta a intenção. Botões grandes e texto servem de apoio quando a audição ou o reconhecimento falham.

Objetivo geral: construir e testar o RIC como protótipo de apoio à pessoa, com privacidade e uso offline sempre que possível. A prioridade é a interação (companhia, lembretes e memória) e a documentação do trabalho para a PAP.

Objetivos específicos:
1. Implementar um sistema de lembretes offline (criar, disparar, «Já fiz» e «Adiar») que funcione sem modelo de linguagem e sem Internet.
2. Desenvolver a interação por voz em português de Portugal (reconhecimento de fala, síntese de voz e wake-word), com botões e texto no ecrã como apoio.
3. Integrar uma LLM local para conversa básica e para ferramentas de lembrete não médico, mantendo os dados no dispositivo por defeito.
4. Construir a interface kiosk (rosto e alertas) num ecrã tactile no mesmo equipamento, com corpo mínimo parado.
5. Garantir memória mínima local (perfil, gostos e histórico curto) e modo cuidador com PIN, de modo a que medicação e lembretes críticos só sejam geridos pelo cuidador.

Versão mínima desta PAP: voz offline em português de Portugal; lembretes que criam, avisam, confirmam e adiam sem depender do modelo de linguagem nem da Internet; memória mínima local (nome, rotinas, gostos) usada numa conversa seguinte; interface em ecrã com rosto e alertas. O reconhecimento de fala offline é a parte mais difícil e ainda frágil; os lembretes e o toque no ecrã garantem a demonstração se a voz falhar pontualmente.
Se só puder mostrar uma função ao júri, será o sistema de lembretes offline: criar um aviso, disparar à hora com som e ecrã, e confirmar com «Já fiz» ou «Adiar».
Funções extra, se sobrar tempo: música da biblioteca local, histórias guardadas, agenda, leitura de livros em voz, meteorologia e notícias.
O caminho principal de hardware é o mini-PC Intel NUC5i3RYH (i3) reaproveitado, com expansão para 16 GB e Linux Mint XFCE — é o equipamento onde o protótipo já corre. Como alternativa estudada (documentada, sem abrir uma etapa própria): Raspberry Pi 5 (8 GB) com AI HAT+ 2 (Hailo-10H). O detalhe está na secção de recursos materiais.
O RIC não diagnostica doenças nem prescreve medicação. Pode lembrar e, se a pessoa disser um valor, registá-lo. Nesta PAP os testes principais são do aluno e de pessoas próximas em cenário simulado. Se no futuro houver testes com utentes idosos reais, será pedido consentimento informado por escrito."""

FASEAMENTO = """O trabalho organiza-se em três etapas, alinhadas com os três relatórios intercalares do calendário oficial da PAP 2026/27. Cada etapa tem data de início, data de fim e subfases internas. Não há uma quarta etapa de desenvolvimento de produto.

Etapa 1 (07/11/2026 a 08/01/2027) — Núcleo fiável e voz.
Início no dia seguinte à planificação (Anexo I, 06/11/2026).
1.1 Lembretes offline, API local e interface kiosk (rosto no ecrã, «Já fiz» e «Adiar»).
1.2 Conversa por voz: reconhecimento de fala (Whisper), síntese Piper, modelo local e ferramentas básicas de lembrete.
1.3 Wake-word contínuo (alvo «ei RIC», com botão de apoio se falhar).
1.4 Deploy no NUC (Linux Mint XFCE, 16 GB, kiosk) e medição de latência.
1.5 1.º relatório intercalar e autoavaliação.

Etapa 2 (09/01/2027 a 17/03/2027) — Companhia e cuidador.
2.1 Música local (pastas, catálogo e leitor).
2.2 Histórias guardadas (texto/meta e síntese de voz).
2.3 Memória e gostos mínimos (histórico curto, resumo e perfil).
2.4 Modo cuidador com PIN (medicação e lembretes críticos só pelo cuidador).
2.5 2.º relatório intercalar e autoavaliação.

Etapa 3 (18/03/2027 a 21/05/2027) — Avisos, polish e fecho técnico.
3.1 Aviso ao cuidador por Telegram quando um lembrete crítico falha.
3.2 Polish de voz, rosto e kiosk; testes do guião de demonstração.
3.3 Documentação, ética e limites; corpo mínimo físico se ainda pendente.
3.4 Stretch, se sobrar tempo: agenda, livros, meteorologia, história gerada, barge-in.
3.5 3.º relatório intercalar e autoavaliação.

Depois destas três etapas (fecho escolar, não é etapa de produto):
• 18/06/2027 — relatório final e entrega do trabalho;
• até 09/07/2027 — apresentação e defesa perante o júri.

Hardware: o caminho principal é o Intel NUC reaproveitado (16 GB, Mint XFCE). O Raspberry Pi 5 com AI HAT+ 2 foi estudado como alternativa e documentado; não abre uma etapa própria. Ficam fora deste calendário a locomoção, os braços e o BackOffice como produto desta PAP."""


def set_cell_text(cell, text: str) -> None:
    """Replace cell text keeping the first paragraph; clear extras."""
    paras = cell.paragraphs
    if not paras:
        cell.add_paragraph(text)
        return
    paras[0].text = text
    for p in paras[1:]:
        p.text = ""


def main() -> None:
    if not SRC.exists():
        raise SystemExit(f"Ficheiro não encontrado: {SRC}")
    shutil.copy2(SRC, backup)
    doc = Document(str(SRC))
    set_cell_text(doc.tables[2].rows[1].cells[0], DESCRICAO.strip())
    set_cell_text(doc.tables[4].rows[1].cells[0], FASEAMENTO.strip())
    doc.save(str(SRC))
    print(f"backup={backup}")
    print(f"updated={SRC}")


if __name__ == "__main__":
    main()
