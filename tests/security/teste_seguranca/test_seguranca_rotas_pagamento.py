
def test_rotas_pagamento_acessiveis(client):
    rotas = [
        "/pagamento/sucesso",
        "/pagamento/pendente",
        "/pagamento/falha"
    ]

    for rota in rotas:
        resposta = client.get(rota)

        assert resposta.status_code == 200


def test_rotas_pagamento_nao_alteram_banco(client):
    from estudos.models import Compra

    quantidade_antes = Compra.query.count()

    rotas = [
        "/pagamento/sucesso",
        "/pagamento/pendente",
        "/pagamento/falha"
    ]

    for rota in rotas:
        client.get(rota)

    quantidade_depois = Compra.query.count()

    assert quantidade_antes == quantidade_depois
