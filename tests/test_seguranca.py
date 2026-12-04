"""Proteções contra abuso: SQL injection, cabeçalhos, limites e uploads."""
from app.protecao import limiter

PDF = b"%PDF-1.4\n%teste\n"


def test_sql_injection_no_login_nao_entra(client_anonimo):
    for payload in ("' OR '1'='1", "1234567' --", "admin'; DROP TABLE tb_alunos; --"):
        r = client_anonimo.post("/api/login", json={"perfil": "aluno", "login": payload, "senha": "' OR '1'='1"})
        assert r.status_code == 401
    # a tabela continua lá: o login normal funciona
    r = client_anonimo.post("/api/login", json={"perfil": "aluno", "login": "7654321", "senha": "Aluno2026!"})
    assert r.status_code == 200


def test_busca_trata_curingas_e_aspas_como_texto(lucas):
    lucas.post("/api/agendamentos", data={"id_motivo": 1, "titulo": "Atestado 100% ok", "id_disciplina": 1,
                                          "documentos": [1]}, files=[("arquivos", ("a.pdf", PDF, "application/pdf"))])
    assert len(lucas.get("/api/agendamentos/meus?q=%").json()) == 1          # acha o "%" literal
    assert lucas.get("/api/agendamentos/meus?q=_").json() == []              # "_" não vira curinga
    assert lucas.get("/api/agendamentos/meus?q=' OR 1=1 --").json() == []


def test_cabecalhos_de_seguranca(client_anonimo):
    r = client_anonimo.get("/")
    assert "script-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["x-content-type-options"] == "nosniff"
    api = client_anonimo.get("/api/saude")
    assert api.headers["cache-control"] == "no-store"


def test_html_sem_script_inline(client_anonimo):
    html = client_anonimo.get("/").text
    assert "<script>" not in html and "onclick=" not in html and "<style>" not in html


def test_corpo_grande_demais_413(lucas):
    r = lucas.post("/api/agendamentos", content=b"x", headers={"Content-Length": str(500 * 1024 * 1024),
                                                              "Content-Type": "application/octet-stream"})
    assert r.status_code == 413


def test_documento_de_outro_motivo_recusado(lucas):
    # "Histórico escolar" (id 2) não é pedido pelo motivo "Entrega de atestado"
    r = lucas.post("/api/agendamentos", data={"id_motivo": 1, "titulo": "Atestado", "id_disciplina": 1, "documentos": [1, 2]},
                   files=[("arquivos", ("a.pdf", PDF, "application/pdf")), ("arquivos", ("b.pdf", PDF, "application/pdf"))])
    assert r.status_code == 422


def test_limite_por_rota_no_login(client_anonimo):
    limiter.enabled = True
    limiter.reset()
    try:
        codigos = [client_anonimo.post("/api/login", json={"perfil": "coordenador", "login": f"x{i}@x.com", "senha": "x"}).status_code
                   for i in range(12)]
        assert codigos[:10] == [401] * 10      # LIMITE_LOGIN = 10/minute
        assert codigos[10] == 429
    finally:
        limiter.enabled = False
        limiter.reset()


def test_limite_por_usuario_logado_mesmo_ip(lucas, beatriz):
    """Dois alunos atrás do mesmo IP (NAT da faculdade): o abuso de um não bloqueia o outro."""
    limiter.enabled = True
    limiter.reset()
    try:
        pedido = {"id_motivo": 5, "titulo": "Matrícula"}      # secretaria: 422 rápido, mas conta no limite
        codigos = [lucas.post("/api/agendamentos", data=pedido).status_code for _ in range(11)]
        assert codigos[:10] == [422] * 10 and codigos[10] == 429   # LIMITE_AGENDAMENTO = 10/minute
        assert beatriz.post("/api/agendamentos", data=pedido).status_code == 422
    finally:
        limiter.enabled = False
        limiter.reset()


def test_origem_de_outro_site_recusada(client_anonimo):
    corpo = {"perfil": "aluno", "login": "1234567", "senha": "Aluno2026!"}
    r = client_anonimo.post("/api/login", json=corpo, headers={"Origin": "http://evil.example"})
    assert r.status_code == 403
    r = client_anonimo.post("/api/login", json=corpo, headers={"Origin": "http://testserver"})
    assert r.status_code == 200


def test_origem_do_codespace_aceita(client_anonimo, monkeypatch):
    # No Codespace o Host chega como localhost, e só o endereço público do próprio Codespace é aceito
    from app import protecao
    monkeypatch.setattr(protecao, "ORIGENS_EXTRAS", {"demo-8000.app.github.dev"})
    corpo = {"perfil": "aluno", "login": "1234567", "senha": "Aluno2026!"}
    r = client_anonimo.post("/api/login", json=corpo, headers={"Origin": "https://outro-8000.app.github.dev"})
    assert r.status_code == 403
    r = client_anonimo.post("/api/login", json=corpo, headers={"Origin": "https://demo-8000.app.github.dev"})
    assert r.status_code == 200


def test_busca_com_colchete(lucas):
    # "[" é curinga no LIKE do SQL Server; aqui só garante que a busca não quebra
    assert lucas.get("/api/agendamentos/meus?q=[a-z]").status_code == 200


def test_telas_sempre_conferidas_no_servidor(client_anonimo):
    # Sem isso o navegador junta index.html novo com app.js antigo depois de uma atualização
    for caminho in ("/", "/js/app.js", "/css/app.css"):
        assert client_anonimo.get(caminho).headers["cache-control"] == "no-cache", caminho
    assert "cross-origin-opener-policy" not in client_anonimo.get("/").headers   # só em HTTPS
