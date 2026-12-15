"""Fluxos dos casos desenhados em HTML (antes eram imagens), para se distribuirem pela altura da tela."""

ICONES = {
    "celular": '<rect x="6" y="2" width="12" height="20" rx="2.5"/><path d="M10 18h4M9 7h6M9 11h6"/>',
    "busca": '<path d="M6 3h8l4 4v4M6 3v18h5"/><circle cx="16" cy="16" r="3.5"/><path d="M18.6 18.6L21 21M9 9h5M9 13h2"/>',
    "conferir": '<circle cx="8" cy="8" r="3.5"/><path d="M2 20c.5-4 3-6 6-6s5.500 2 6 6M14 8l2 2 4-4"/>',
    "etiqueta": '<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.500" cy="8.500" r="1.500"/>',
    "salvar": '<path d="M4 4h13l3 3v13H4z"/><path d="M8 4v5h8V4M8 20v-6h8v6"/>',
    "banco": '<path d="M3 9l9-6 9 6zM5 10v8M10 10v8M14 10v8M19 10v8M3 21h18"/>',
    "entra": '<path d="M3 12h10M9 7l5 5-5 5"/><path d="M15 4h5v16h-5"/>',
    "sai": '<path d="M10 4H5v16h5M10 12h11M17 7l5 5-5 5"/>',
    "linhas": '<path d="M3 3v18h18M6 16l4-5 4 2 6-8"/>',
    "ideia": '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>',
    "qr": '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><path d="M14 14h3v3h-3zM20 14v1M14 20h1M18 18h3v3h-3z"/>',
    "avisa": '<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 21h4"/>',
    "panela": '<path d="M4 10h16v7a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3zM2 11h2M20 11h2M9 6h6M12 6v4"/>',
    "caixa": '<rect x="3" y="11" width="18" height="10" rx="2"/><path d="M7 11V7h10v4M9 3h6v4M7 15h2M11 15h2M15 15h2"/>',
    "camera": '<rect x="2" y="6" width="14" height="12" rx="2.5"/><path d="M16 10.500l6-3.500v10l-6-3.500M6 10h2"/>',
    "alerta": '<path d="M12 3L2.5 20h19zM12 10v4M12 17v.5"/>',
    "video": '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M10 9l5 3-5 3z"/>',
    "regras": '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 3h6v3H9zM8 11l1.500 1.500L12 10M14 11h2M8 16l1.500 1.500L12 15M14 16h2"/>',
    "calculo": '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M8 3v4M16 3v4M8 14h2M14 14h2M8 18h2"/>',
    "balanca": '<path d="M12 4v17M7 21h10M4 7h16M4 7l-3 7h6zM20 7l-3 7h6z"/>',
    "tarefas": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M7 9l1.500 1.500L11 8M13 9h4M7 16v-2M11 17v-4M15 17v-3"/>',
}

# (icone, titulo, descricao); "foco" = passos com intervencao humana (unicos em laranja); "rodape" = selos do fim
FLUXOS = {
    "leitura": {"foco": (2, 4), "passos": [
        ("celular", "Entrada", "Nota de balcão, PDF ou nota fiscal"),
        ("busca", "Leitura e pareamento", "A IA lê e sugere o produto de cada item"),
        ("conferir", "Conferência", "Avisa duplicidade. No empate, você escolhe"),
        ("etiqueta", "Custo e preço", "Se o custo muda, propõe novo preço de venda pela margem do departamento"),
        ("salvar", "Gravação", "Com seu OK, atualiza preços e cardápio")],
        "rodape": []},
    "fluxo": {"foco": (4,), "passos": [
        ("banco", "Saldo de agora", "Bancos e cofre, conferidos"),
        ("entra", "Entradas", "Vendas a cair e vendas previstas"),
        ("sai", "Saídas", "Contas, cheques e compras estimadas"),
        ("linhas", "Cenários", "Cauteloso, provável e otimista"),
        ("ideia", "Sugestão", "Você decide se remaneja")],
        "rodape": ["<i class=\"ponto verde\"></i>Verde", "<i class=\"ponto amarelo\"></i>Amarelo", "<i class=\"ponto vermelho\"></i>Vermelho"]},
    "pedidos": {"foco": (), "passos": [
        ("celular", "Cardápio digital", "O cliente faz o pedido com apoio da IA"),
        ("qr", "Pix", "Cobrança com valor e prazo"),
        ("avisa", "Baixa automática", "O banco confirma o Pix na hora"),
        ("panela", "Aceite", "O pedido entra sozinho na cozinha"),
        ("caixa", "Caixa", "Venda baixada e conferida com o extrato")],
        "rodape": ["Cancelou? Pix devolvido", "Conferência a cada minuto"]},
    "perdas": {"foco": (3,), "passos": [
        ("camera", "Câmeras e PDV", "Monitoramento do caixa integrado ao PDV"),
        ("alerta", "Indício", "A IA marca um possível erro ou furto"),
        ("avisa", "Aviso", "Notificação no celular do gestor"),
        ("video", "Conferência", "Você vê as imagens e decide")],
        "rodape": ["Só indício, nunca prova", "Quem decide é o gestor"]},
    "escala": {"foco": (0, 4), "passos": [
        ("regras", "Regras", "Turnos, folgas e limites definidos"),
        ("calculo", "Cálculo", "A otimização monta o ano inteiro"),
        ("balanca", "Equidade", "Turnos e folgas divididos com justiça"),
        ("celular", "Minha escala", "Cada funcionário vê seu turno e funções"),
        ("tarefas", "Tarefas", "Checklist por função, com conferência do gestor")],
        "rodape": ["Turnos cobertos", "Sobrecarga e ociosidade", "Nota mensal"]},
}

PAGINAS = {"leitura_documentos.html": "leitura", "fluxo_caixa_caso.html": "fluxo",
           "cardapio_digital.html": "pedidos", "cameras_caso.html": "perdas", "escala_equipe.html": "escala"}


def icone(nome: str) -> str:
    return ('<svg class="ic" width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONES[nome]}</svg>')


def fluxo(chave: str) -> str:
    """Lista de passos da pagina de cada caso, com os selos do fim."""
    dados = FLUXOS[chave]
    partes = []
    if dados["foco"]:
        partes.append('<li class="legenda"><i></i>Amarelo: conferência e decisão humana</li>')
    for i, (ic, titulo, desc) in enumerate(dados["passos"]):
        classe = "passo-f foco" if i in dados["foco"] else "passo-f"
        if i == len(dados["passos"]) - 1:  # duas etapas por linha; a classe diz para onde a seta aponta
            classe += " fim" if i % 2 else " fim so"
        else:
            classe += " dir" if i % 2 else " esq"
        partes.append(f'<li class="{classe}"><i class="ico">{icone(ic)}</i><span class="txt"><strong>{titulo}</strong><span>{desc}</span></span></li>')
    selos = "".join(f"<span>{s}</span>" for s in dados["rodape"])
    if selos:
        partes.append(f'<li class="rodape-f">{selos}</li>')
    linhas = f"repeat({(len(dados['passos']) + 1) // 2},minmax(0,1fr))"
    if dados["foco"]:
        linhas = "auto " + linhas
    if selos:
        linhas += " auto"
    return f'<ol class="fluxo grade" style="grid-template-rows:{linhas}">{"".join(partes)}</ol>'
