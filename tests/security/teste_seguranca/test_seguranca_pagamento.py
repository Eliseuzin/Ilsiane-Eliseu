# from estudos.routes import sdk
# from estudos.models import Compra, ItemCompra
# from unittest.mock import patch


# # def test_falha_mercado_pago_reverte_compra(client):

# #     preference = sdk.preference()

# #     with patch.object(
# #         type(preference),
# #         "create",
# #         return_value={"status": 500, "response": {}}
# #     ):

# #         resposta = client.post(
# #             "/criar_pagamento",
# #             json={
# #                 "presentes": [
# #                     {
# #                         "id": 1,
# #                         "quantity": 1
# #                     }
# #                 ]
# #             }
# #         )

# #     assert resposta.status_code == 502

# #     assert Compra.query.count() == 0
# #     assert ItemCompra.query.count() == 0
# # //////////////////////////////////////////////////////////


# # def test_resposta_incompleta_mercado_pago_reverte_compra(client):

# #     preference = sdk.preference()

# #     with patch.object(
# #         type(preference),
# #         "create",
# #         return_value={
# #             "status": 201,
# #             "response": {}
# #         }
# #     ):

# #         resposta = client.post(
# #             "/criar_pagamento",
# #             json={
# #                 "presentes": [
# #                     {
# #                         "id": 1,
# #                         "quantity": 1
# #                     }
# #                 ]
# #             }
# #         )

# #     assert resposta.status_code == 502

# #     assert resposta.get_json()["erro"] == (
# #         "O Mercado Pago não retornou o link de pagamento."
# #     )

# #     assert Compra.query.count() == 0
# #     assert ItemCompra.query.count() == 0

# # O Mercado Pago apresenta uma falha.
# # O Mercado Pago responde, mas não fornece os dados necessários para iniciar o checkout

# # ///////////////////////////////////////////////

# from unittest.mock import patch

# from estudos.models import Compra, ItemCompra, db


# # def test_falha_ao_salvar_item_reverte_compra(client):

# #     with patch.object(
# #         db.session,
# #         "add",
# #         side_effect=Exception("Falha simulada ao salvar item")
# #     ):

# #         resposta = client.post(
# #             "/criar_pagamento",
# #             json={
# #                 "presentes": [
# #                     {
# #                         "id": 1,
# #                         "quantity": 1
# #                     }
# #                 ]
# #             }
# #         )

# #     assert resposta.status_code == 500

# #     assert Compra.query.count() == 0
# #     assert ItemCompra.query.count() == 0

# # def test_falha_ao_salvar_item_depois_da_compra(client):

# #     add_original = db.session.add
# #     chamadas = 0

# #     def add_com_falha_na_segunda_chamada(objeto):
# #         nonlocal chamadas
# #         chamadas += 1

# #         if chamadas == 2:
# #             raise Exception("Falha simulada ao salvar item")

# #         return add_original(objeto)

# #     with patch.object(
# #         db.session,
# #         "add",
# #         side_effect=add_com_falha_na_segunda_chamada
# #     ):

# #         resposta = client.post(
# #             "/criar_pagamento",
# #             json={
# #                 "presentes": [
# #                     {
# #                         "id": 1,
# #                         "quantity": 1
# #                     }
# #                 ]
# #             }
# #         )

# #     assert chamadas == 2
# #     assert resposta.status_code == 500

# #     assert Compra.query.count() == 0
# #     assert ItemCompra.query.count() == 0

# # /////////////////////////////////////////////
# # def test_falha_no_commit_reverte_compra(client):

# #     preference = sdk.preference()

# #     with patch.object(
# #         type(preference),
# #         "create",
# #         return_value={
# #             "status": 201,
# #             "response": {
# #                 "id": "TEST-PREFERENCE-123",
# #                 "init_point": "https://example.com/checkout"
# #             }
# #         }
# #     ), patch.object(
# #         db.session,
# #         "commit",
# #         side_effect=Exception("Falha simulada no commit")
# #     ):

# #         resposta = client.post(
# #             "/criar_pagamento",
# #             json={
# #                 "presentes": [
# #                     {
# #                         "id": 1,
# #                         "quantity": 1
# #                     }
# #                 ]
# #             }
# #         )

# #     assert resposta.status_code == 500

# #     assert Compra.query.count() == 0
# #     assert ItemCompra.query.count() == 0
# # /////////////////////////////////////////

# def test_pagamento_criado_com_sucesso(client):

#     preference = sdk.preference()

#     with patch.object(
#         type(preference),
#         "create",
#         return_value={
#             "status": 201,
#             "response": {
#                 "id": "TEST-PREFERENCE-123",
#                 "init_point": "https://example.com/checkout"
#             }
#         }
#     ):

#         resposta = client.post(
#             "/criar_pagamento",
#             json={
#                 "presentes": [
#                     {
#                         "id": 1,
#                         "quantity": 1
#                     }
#                 ]
#             }
#         )

#     assert resposta.status_code == 200

#     dados = resposta.get_json()

#     assert dados["id"] == "TEST-PREFERENCE-123"
#     assert dados["link"] == "https://example.com/checkout"

#     compra = Compra.query.one()

#     assert compra.preference_id == "TEST-PREFERENCE-123"
#     assert compra.status == "pendente"

#     assert ItemCompra.query.count() == 1