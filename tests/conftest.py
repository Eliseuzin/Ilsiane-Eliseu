
# import pytest
# import os
# # pytest tests/security/test_seguranca_carrinho.py -v para executar os testes
# # Força um banco SQLite em memória antes de importar a aplicação.
# # Assim, os testes não utilizam o banco de produção.
# os.environ["DATABASE_URL"] = "sqlite:///:memory:"

# from app import app
# from estudos.models import db

# @pytest.fixture
# def client():
#     app.config["TESTING"] = True

#     with app.app_context():
#         db.drop_all()
#         db.create_all()

#         with app.test_client() as client:
#             yield client

#         db.session.remove()
#         db.drop_all()
