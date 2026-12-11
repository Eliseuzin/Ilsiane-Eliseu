
import os
from flask import Flask
from estudos.models import db

app = Flask(
    __name__,
    template_folder="estudos/templates",
    static_folder="estudos/static"
)

# inicio correcao erro e deu certo
# Configuração do banco de dados
# ambiente = os.getenv("APP_ENV", "development").lower()
# database_url = os.getenv("DATABASE_URL")

# if ambiente == "production":

#     if not database_url:
#         raise RuntimeError("DATABASE_URL não configurada em produção.")

#     # Compatibilidade com URLs antigas do PostgreSQL
#     if database_url.startswith("postgres://"):
#         database_url = database_url.replace(
#             "postgres://",
#             "postgresql://",
#             1
#         )

# else:
#     database_url = "sqlite:///casamento.db"

# app.config["SQLALCHEMY_DATABASE_URI"] = database_url
# app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
# fim correcao erro e deu certo

# Inicializa o banco


# incio erro que deu, mas sempre dava certo, mas agora deu erro

database_url = os.getenv("DATABASE_URL")
from urllib.parse import urlparse

# if database_url:
#     banco = urlparse(database_url)

#     print("Banco detectado:")
#     print("Tipo:", banco.scheme)
#     print("Host:", banco.hostname)
#     print("Porta:", banco.port)
# else:
#     print("DATABASE_URL não encontrada. Utilizando SQLite.")

# Compatibilidade com URLs antigas do PostgreSQL
if database_url and database_url.startswith("postgres://"):
    database_url = database_url.replace(
        "postgres://",
        "postgresql://",
        1
    )

app.config["SQLALCHEMY_DATABASE_URI"] = (
    database_url or "sqlite:///casamento.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Inicializa o banco
db.init_app(app)

from estudos.routes import routes
app.register_blueprint(routes)

# Cria as tabelas que ainda não existem
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
# fim erro que deu, mas sempre dava certo, mas agora deu erro





db.init_app(app)

from estudos.routes import routes
app.register_blueprint(routes)

# Cria as tabelas que ainda não existem
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)