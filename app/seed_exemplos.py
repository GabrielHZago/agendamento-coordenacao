"""Agendamentos de exemplo para demonstração: python -m app.seed_exemplos

Roda depois do seed_demo. Os pedidos passam pela própria API, com todas as regras valendo
(horário livre, antecedência, um pedido futuro por aluno, documento obrigatório).
Só o histórico (reuniões que já aconteceram) vai direto no banco, porque a API não deixa marcar no passado.
Não faz nada se já houver agendamentos: não mexe no que alguém criou.

Cria: um terceiro aluno (RA 2223334 / Aluno2026!), três reuniões confirmadas, dois atestados pendentes,
um horário bloqueado pela coordenação e, no histórico do Lucas, uma reunião realizada e avaliada
e outra cancelada.
"""
from datetime import datetime, timedelta

from sqlalchemy import func, select

from . import seed_demo
from .database import SessionLocal
from .models import Agendamento, Aluno, Avaliacao, Disciplina, Gestor, Motivo
from .protecao import limiter

SENHA_ALUNO, SENHA_COORD = "Aluno2026!", "Coord2026!"


def _ids():
    with SessionLocal() as db:
        motivo = {m.nome: m.id for m in db.scalars(select(Motivo))}
        disc = {d.nome: d.id for d in db.scalars(select(Disciplina))}
        lucas = db.scalar(select(Aluno.id).where(Aluno.ra == "1234567"))
        gestor = db.scalar(select(Gestor.id).where(Gestor.email == "coordenacao@demo.edu"))
        ja_tem = db.scalar(select(func.count()).select_from(Agendamento))
    return motivo, disc, lucas, gestor, ja_tem


def _por_nome(nomes, inicio):
    """Id do primeiro nome que começa com `inicio` (os nomes dos motivos podem ter complemento)."""
    return next(v for k, v in nomes.items() if k.startswith(inicio))


def main() -> None:
    from fastapi.testclient import TestClient   # import aqui: só este script precisa do httpx

    from .main import app

    seed_demo.main()
    motivo, disc, id_lucas, id_gestor, ja_tem = _ids()
    if ja_tem:
        print(f"Já existem {ja_tem} agendamentos; exemplos não criados.")
        return

    limiter.enabled = False          # o script faz vários logins seguidos; os limites são para gente de fora

    def entra(perfil, login, senha):
        c = TestClient(app)
        r = c.post("/api/login", json={"perfil": perfil, "login": login, "senha": senha})
        assert r.status_code == 200, r.text
        return c

    anon = TestClient(app)
    r = anon.post("/api/alunos", json={"nome": "Rafael Souza", "ra": "2223334", "email": "rafael@aluno.demo.edu",
                                       "id_curso": 1, "senha": SENHA_ALUNO, "celular": "11988887777",
                                       "aceita_whatsapp": True, "aceite_lgpd": True})
    assert r.status_code in (201, 409), r.text

    lucas = entra("aluno", "1234567", SENHA_ALUNO)
    bea = entra("aluno", "7654321", SENHA_ALUNO)
    rafael = entra("aluno", "2223334", SENHA_ALUNO)
    coord = entra("coordenador", "coordenacao@demo.edu", SENHA_COORD)

    def marca(cli, id_motivo, id_disc, titulo, descricao, dia, hora):
        """Marca no `dia`-ésimo dia com horário livre, no `hora`-ésimo horário (ou no último, se houver menos)."""
        dias = [d for d in cli.get(f"/api/horarios/livres?id_motivo={id_motivo}&id_disciplina={id_disc}").json()
                if d["horarios"]]
        livres = dias[min(dia, len(dias) - 1)]["horarios"]
        h = livres[min(hora, len(livres) - 1)]
        r = cli.post("/api/agendamentos", data={"id_motivo": id_motivo, "titulo": titulo, "descricao": descricao,
                                                "id_disciplina": id_disc, "inicio": h["inicio"],
                                                "id_gestor": h["gestor_id"]})
        assert r.status_code == 201, r.text

    m_nota, m_reprov = _por_nome(motivo, "Nota"), _por_nome(motivo, "Reprovação")
    m_analise, m_atestado = _por_nome(motivo, "Análise curricular"), _por_nome(motivo, "Entrega de atestado")
    marca(lucas, m_nota, disc["Banco de Dados"], "Nota da AV1 não lançada",
          "Fiz a prova e a nota ainda não aparece no portal.", 0, 2)
    marca(bea, m_reprov, disc["Redes de Computadores"], "Como refazer Redes de Computadores",
          "Reprovei por falta e quero saber as opções.", 1, 4)
    marca(rafael, m_analise, disc["Banco de Dados"], "Aproveitamento de disciplinas",
          "Vim transferido de outra faculdade.", 2, 0)

    pdf = b"%PDF-1.4\n% atestado de exemplo\n"
    for cli, titulo, d, arq in ((bea, "Atestado de 2 dias", "Programação Web", "atestado_beatriz.pdf"),
                                (rafael, "Atestado médico", "Banco de Dados", "atestado.pdf")):
        r = cli.post("/api/agendamentos", data={"id_motivo": m_atestado, "titulo": titulo,
                                                "id_disciplina": disc[d], "documentos": 1},
                     files=[("arquivos", (arq, pdf, "application/pdf"))])
        assert r.status_code == 201, r.text

    # Bloqueio da coordenação na próxima quinta, 15h às 16h (se cair sobre uma reunião, ela é cancelada: RN11)
    hoje = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    quinta = hoje + timedelta(days=(3 - hoje.weekday()) % 7 or 7)
    r = coord.post("/api/reservas", json={"inicio": (quinta + timedelta(hours=15)).isoformat(),
                                          "fim": (quinta + timedelta(hours=16)).isoformat(),
                                          "motivo": "Reunião institucional", "confirmar": True})
    assert r.status_code == 201, r.text

    # Histórico do Lucas: uma reunião realizada e avaliada, outra cancelada por ele
    with SessionLocal() as db:
        passado = hoje - timedelta(days=12) + timedelta(hours=19)
        sala = "Bloco A, 2º andar, sala 204"
        feita = Agendamento(id_aluno=id_lucas, id_gestor=id_gestor, id_motivo=m_reprov,
                            id_disciplina=disc["Redes de Computadores"], id_status=5, inicio=passado,
                            fim=passado + timedelta(minutes=30), local=sala,
                            titulo="Dúvida sobre a rematrícula em Redes",
                            descricao="Conversa sobre como refazer a disciplina.", criado_em=passado - timedelta(days=3))
        db.add(feita)
        db.flush()
        db.add(Avaliacao(id_agendamento=feita.id, nota=9, comentario="Atendimento rápido e claro."))
        db.add(Agendamento(id_aluno=id_lucas, id_gestor=id_gestor, id_motivo=m_nota,
                           id_disciplina=disc["Engenharia de Software"], id_status=4,
                           inicio=passado + timedelta(days=5), fim=passado + timedelta(days=5, minutes=20),
                           local=sala, titulo="Trabalho de Engenharia de Software",
                           observacao="Cancelada pelo aluno", cancelado_por="ALUNO", criado_em=passado))
        db.commit()
    print("Exemplos criados: 3 reuniões confirmadas, 2 atestados pendentes, 1 bloqueio e histórico do Lucas.")
    print("  Aluno extra: RA 2223334 / Aluno2026!")


if __name__ == "__main__":
    main()
