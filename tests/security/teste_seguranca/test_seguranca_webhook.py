# import os
# from unittest.mock import patch


# def test_webhook_sem_assinatura_retorna_401(client):

#     with patch.dict(
#         os.environ,
#         {"MP_WEBHOOK_SECRET": "segredo_teste"}
#     ):

#         resposta = client.post(
#             "/webhook/mercadopago",
#             json={
#                 "type": "payment",
#                 "data": {
#                     "id": "123456"
#                 }
#             }
#         )

#     assert resposta.status_code == 401

#     assert resposta.get_json()["erro"] == (
#         "Cabeçalhos de assinatura ausentes"
#     )