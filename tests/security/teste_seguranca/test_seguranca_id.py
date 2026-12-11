# # O Flask disponibiliza um recurso chamado test_client().
# # Ele permite fazer requisições HTTP para sua aplicação sem precisar:
# def test_id_inexistente_nao_cria_pagamento(client):
#     resposta = client.post(
#         "/criar_pagamento",
#         json={
#             "presentes": [
#                 {"id": 999999, "quantity": 1}
#             ]
#         }
#     )

#     assert resposta.status_code == 400
#     assert "não encontrado" in resposta.get_json()["erro"]


# def test_id_booleano_e_rejeitado(client):
#     resposta = client.post(
#         "/criar_pagamento",
#         json={
#             "presentes": [
#                 {"id": True, "quantity": 1}
#             ]
#         }
#     )

#     assert resposta.status_code == 400
#     assert resposta.get_json()["erro"] == "ID do presente inválido."


# def test_id_decimal_e_rejeitado(client):
#     resposta = client.post(
#         "/criar_pagamento",
#         json={
#             "presentes": [
#                 {"id": 1.5, "quantity": 1}
#             ]
#         }
#     )

#     assert resposta.status_code == 400
#     assert resposta.get_json()["erro"] == "ID do presente inválido."
