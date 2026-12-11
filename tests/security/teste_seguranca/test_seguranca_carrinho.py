
# def test_item_invalido_no_carrinho(client):
#     resposta = client.post(
#         "/criar_pagamento",
#         json={
#             "presentes": ["item_invalido"]
#         }
#     )

#     assert resposta.status_code == 400
#     assert resposta.get_json()["erro"] == "Item do carrinho inválido."


# def test_carrinho_nao_pode_ser_texto(client):
#     resposta = client.post(
#         "/criar_pagamento",
#         json={
#             "presentes": "liquidificador"
#         }
#     )

#     assert resposta.status_code == 400
#     assert resposta.get_json()["erro"] == "Carrinho vazio ou inválido."


# def test_corpo_json_deve_ser_um_objeto(client):
#     resposta = client.post(
#         "/criar_pagamento",
#         json=[
#             {"id": 1, "quantity": 1}
#         ]
#     )

#     assert resposta.status_code == 400


# def test_item_none_no_carrinho(client):
#     resposta = client.post(
#         "/criar_pagamento",
#         json={
#             "presentes": [None]
#         }
#     )

#     assert resposta.status_code == 400

