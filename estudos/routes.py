from flask import Blueprint, render_template
from lista_presentes import presentes
from estudos.models import Pagamento, db
# inicio de validaçao da notificaçao do webhook do Mercado Pago
import os
import hmac
import hashlib
# fim de validaçao da notificaçao do webhook do Mercado Pago

# inicio do teste duplicado do webhook do Mercado Pago para receber notificações de pagamento
from sqlalchemy.exc import IntegrityError



routes = Blueprint("routes", __name__)


@routes.route("/")
def inicio():
    # print("========== ENTROU NA ROTA INICIO ==========")
    # print("PRESENTES:", presentes)

    return render_template(
        "index.html",
        presentes=presentes
    )


# incio integração com o Mercado Pago


# pip install python-dotenv
# pip freeze > requirements.txt
from mercadopay import API_MERCADO_PAGO_ACCESS_TOKEN
# print("========== API_MERCADO_PAGO_ACCESS_TOKEN ==========")
# print(API_MERCADO_PAGO_ACCESS_TOKEN)

# pip install mercadopago
# pip freeze > requirements.txt
# print("Token carregado:", bool(API_MERCADO_PAGO_ACCESS_TOKEN))

import mercadopago

# from mercadopay import API_MERCADO_PAGO_ACCESS_TOKEN
sdk = mercadopago.SDK(API_MERCADO_PAGO_ACCESS_TOKEN)


# @routes.route("/criar_pagamento", methods=["POST"])
# def criar_pagamento():

#     preference_data = {
#         "items": [
#             {
#                 "title": "Presente de casamento",
#                 "quantity": 1,
#                 "unit_price": 10.00
#             }
#         ]
#     }

#     preference_response = sdk.preference().create(preference_data)

#     print("====================================")
#     print("RESPOSTA DO MERCADO PAGO:")
#     print(preference_response)
#     print("====================================")

#     return preference_response

from flask import Blueprint, render_template, request

from estudos.models import Compra, ItemCompra, db
from decimal import Decimal


@routes.route("/criar_pagamento", methods=["POST"])
def criar_pagamento():
    # - Primeiro recebemos o JSON.
    # - Depois verificamos se ele é um dicionário.
    # - Se não for, interrompemos a requisição com HTTP 400.
    # - Somente depois acessamos dados.get().
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return {"erro": "Dados enviados em formato inválido."}, 400
    itens_carrinho = dados.get("presentes", [])
    # fim

    if not isinstance(itens_carrinho, list) or not itens_carrinho:
        return {"erro": "Carrinho vazio ou inválido."}, 400

    itens_mp = []
    itens_banco = []
    valor_total = Decimal("0.00")

    try:
        # inicio impedir valores boleanos, negativos, decimais, textos e valores grandes
        for item in itens_carrinho:

            if not isinstance(item, dict):
                return {"erro": "Item do carrinho inválido."}, 400

            id_presente = item.get("id")

            if not isinstance(id_presente, int) or isinstance(id_presente, bool):
                return {"erro": "ID do presente inválido."}, 400
            # fim impedir valores boleanos, negativos, decimais, textos e valores grandes


            # impedir valores, como 0, negativo, valores grandes, textos, decimal e boleano
            if not isinstance(item.get("quantity"), int) or isinstance(item.get("quantity"), bool):
                return {"erro": "Quantidade inválida."}, 400

            quantidade = item["quantity"]

            if quantidade <= 0 or quantidade > 20:
                return {"erro": "Quantidade fora do limite permitido."}, 400

            # Busca o presente na lista oficial do projeto.
            presente = next(
                (
                    p for p in presentes
                    if p["id"] == id_presente
                ),
                None
            )

            if presente is None:
                return {
                    "erro": f"Presente com ID {id_presente} não encontrado."
                }, 400

            # inicio do preço que vem do servidor, não do navegador.
            preco = Decimal(str(presente["preco"])).quantize(
                Decimal("0.01")
            )

            if not preco.is_finite() or preco <= 0:
                return {
                    "erro": "O preço do presente é inválido."
                }, 400

            subtotal = (preco * quantidade).quantize(
                Decimal("0.01")
            )

            valor_total += subtotal

            # fim do preço que vem do servidor, não do navegador.

            itens_mp.append({
                "title": presente["nome"].strip(),
                "quantity": quantidade,
                "unit_price": float(preco),
                "currency_id": "BRL"
            })

            itens_banco.append({
                "presente_id": id_presente,
                "nome_presente": presente["nome"].strip(),
                "quantidade": quantidade,
                "valor_unitario": preco,
                "subtotal": subtotal
            })
    
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return {"erro": "Os dados dos presentes são inválidos."}, 400
    try:
        # Cria a compra no banco.
        compra = Compra(
            valor_total=valor_total,
            status="pendente"
        )

        db.session.add(compra)
        db.session.flush()

        # Associa cada presente à compra criada.
        for item_banco in itens_banco:
            item_banco["compra_id"] = compra.id
            db.session.add(ItemCompra(**item_banco))


        # inicio urls de retorno e webhook para o Mercado Pago
        BASE_URL = "https://convite-para-nosso-casamento.onrender.com"


        preference_data = {
            "items": itens_mp,

            # Permite localizar esta compra no webhook.
            "external_reference": compra.referencia,

            "back_urls": {
                "success": f"{BASE_URL}/pagamento/sucesso?referencia={compra.referencia}",
                "pending": f"{BASE_URL}/pagamento/pendente?referencia={compra.referencia}",
                "failure": f"{BASE_URL}/pagamento/falha?referencia={compra.referencia}",
            },

            "auto_return": "approved",

            "notification_url": (
                f"{BASE_URL}/webhook/mercadopago"
            )
        }
        # fim urls de retorno e webhook para o Mercado Pago


        # Solicita a criação do checkout ao Mercado Pago.
        resposta_mp = sdk.preference().create(preference_data)

        if resposta_mp.get("status") not in (200, 201):
            db.session.rollback()
            logger.error(
                "Falha ao criar preferência: HTTP %s",
                resposta_mp.get("status")
            )
            return {
                "erro": "Não foi possível iniciar o pagamento, tente mais tarde."
            }, 502

        preference = resposta_mp.get("response", {})
        preference_id = preference.get("id")
        link_pagamento = preference.get("init_point")

        if not preference_id or not link_pagamento:
            db.session.rollback()
            logger.error("Resposta incompleta ao criar preferência.")
            return {
                "erro": "O Mercado Pago não retornou o link de pagamento."
            }, 502

        # Guarda a preferência e confirma a compra no banco.
        compra.preference_id = str(preference_id)
        db.session.commit()

        logger.info(
            "COMPRA Criada: id=%s, referencia=%s, preference_id=%s, banco=%s",
            compra.id,
            compra.referencia,
            compra.preference_id,
            db.engine.url.database
        )
        # sso retorna literalmente o texto "preference_id", e não o ID real da preferência
        return {
            "id": str(preference_id),
            "link": link_pagamento
        },200

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao registrar compra ou criar pagamento.")

        return {
            "erro": "Ocorreu um erro ao iniciar o pagamento."
        }, 500

# fim integração com o Mercado Pago


# Rotas de retorno do Mercado Pago

@routes.route("/pagamento/sucesso", methods=["GET"])
def pagamento_sucesso():

    referencia = request.args.get("referencia")

    compra = Compra.query.filter_by(
        referencia=referencia
    ).first() if referencia else None

    if compra is None:
        return render_template("pagamento/pendente.html"), 200

    if compra.status == "approved":
        return render_template("pagamento/sucesso.html"), 200

    if compra.status in ("pending", "in_process"):
        return render_template("pagamento/pendente.html"), 200

    return render_template("pagamento/falha.html"), 200


@routes.route("/pagamento/pendente", methods=["GET"])
def pagamento_pendente():

    referencia = request.args.get("referencia")

    compra = Compra.query.filter_by(
        referencia=referencia
    ).first() if referencia else None

    if compra and compra.status == "approved":
        return render_template("pagamento/sucesso.html"), 200

    return render_template("pagamento/pendente.html"), 200


@routes.route("/pagamento/falha", methods=["GET"])
def pagamento_falha():

    referencia = request.args.get("referencia")

    compra = Compra.query.filter_by(
        referencia=referencia
    ).first() if referencia else None

    if compra and compra.status == "approved":
        return render_template("pagamento/sucesso.html"), 200

    return render_template("pagamento/falha.html"), 200

# Fim das rotas de retorno



# inicio rota para consultar status do pagamento
@routes.route("/pagamento/status/<referencia>", methods=["GET"])
def consultar_status_pagamento(referencia):

    compra = Compra.query.filter_by(
        referencia=referencia
    ).first()

    if compra is None:
        return jsonify({
            "status": "nao_encontrado"
        }), 404

    return jsonify({
        "status": compra.status
    }), 200
# fim rota para consultar status do pagamento



from flask import request, jsonify
import logging

logger = logging.getLogger(__name__)

# inicio webhook do Mercado Pago para receber notificações de pagamento

@routes.route("/webhook/mercadopago", methods=["POST"])
def webhook_mercadopago():
    dados = request.get_json(silent=True) or {}

    tipo = (
        dados.get("type")
        or request.args.get("type")
        or request.args.get("topic")
    )

    payment_id = (
        dados.get("data", {}).get("id")
        or request.args.get("data.id")
        or (
            request.args.get("id")
            if tipo == "payment"
            else None
        )
    )

    logger.info(
        "Webhook recebido: tipo=%s, payment_id=%s",
        tipo,
        payment_id
    )



    
    # inicio Valida a assinatura enviada pelo Mercado Pago.
    segredo = os.getenv("MP_WEBHOOK_SECRET")
    segredo= segredo.strip() if segredo else None

    if not segredo:
        logger.error("Segredo do webhook não configurado.")
        return jsonify({
            "erro": "Configuração de segurança indisponível"
        }), 500

    assinatura = request.headers.get("x-signature", "")
    request_id = request.headers.get("x-request-id", "")

    partes_assinatura = {}

    for parte in assinatura.split(","):
        chave_valor = parte.strip().split("=", 1)

        if len(chave_valor) == 2:
            partes_assinatura[chave_valor[0]] = chave_valor[1]

    timestamp = partes_assinatura.get("ts")
    assinatura_recebida = partes_assinatura.get("v1")

    # O ID usado na assinatura deve corresponder ao da notificação.
    data_id = (
        request.args.get("data.id")
        or dados.get("data", {}).get("id")
    )

    if not all([
        data_id,
        request_id,
        timestamp,
        assinatura_recebida
    ]):
        return jsonify({
            "erro": "Cabeçalhos de assinatura ausentes"
        }), 401

    # Manifesto usado pelo Mercado Pago para gerar a assinatura.
    manifesto = (
        f"id:{str(data_id).lower()};"
        f"request-id:{request_id};"
        f"ts:{timestamp};"
    )

    assinatura_calculada = hmac.new(
        segredo.encode("utf-8"),
        manifesto.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    
    logger.info(
        "Diagnóstico webhook: data_id=%s, "
        "request_id_presente=%s, "
        "timestamp_presente=%s, "
        "assinatura_presente=%s",
        data_id,
        bool(request_id),
        bool(timestamp),
        bool(assinatura_recebida)
    )


    if not hmac.compare_digest(
        assinatura_calculada,
        assinatura_recebida
    ):
        logger.info(
        "Webhook assinatura: data_id=%s, request_id_presente=%s, "
        "timestamp_presente=%s, assinatura_presente=%s",
        data_id,
        bool(request_id),
        bool(timestamp),
        bool(assinatura_recebida)
    )
        logger.warning("Assinatura inválida no webhook.")
        return jsonify({
            "erro": "Assinatura inválida"
        }), 401

    # fim Valida a assinatura enviada pelo Mercado Pago.



    # Ignora notificações que não sejam de pagamento.
    if tipo != "payment":
        return jsonify({
            "status": "notificacao_ignorada"
        }), 200

    if not payment_id:
        return jsonify({
            "erro": "ID do pagamento ausente"
        }), 400


    try:
        # inicio Consulta o pagamento diretamente ao Mercado Pago.
        resposta = sdk.payment().get(str(payment_id))

        status_http = resposta.get("status")

        if status_http != 200:
            logger.warning(
                "Consulta Mercado Pago não concluída: "
                "payment_id=%s, status_http=%s",
                payment_id,
                status_http
            )

            # O ID 123456 da simulação pode não corresponder
            # a um pagamento real consultável.
            # Não altera o status da compra nesse caso.
            if str(payment_id) == "123456":
                return jsonify({
                    "status": "pagamento_de_teste_nao_encontrado"
                }), 200

            # Mantém a possibilidade de nova tentativa para
            # outros IDs, caso a API esteja temporariamente indisponível.
            return jsonify({
                "erro": "Falha ao consultar pagamento"
            }), 502

        pagamento = resposta.get("response", {})
        status_pagamento = pagamento.get("status")
        # fim Consulta o pagamento diretamente ao Mercado Pago.


        # Identifica a compra criada antes do checkout.
        referencia = pagamento.get("external_reference")

        logger.info(
                "Pagamento consultado: id=%s, status=%s, referencia=%s",
                payment_id,
                status_pagamento,
                referencia
            )

        if not referencia:
            logger.error(
                "Pagamento %s sem external_reference",
                payment_id
            )
            return jsonify({
                "status": "referencia_ausente"
            }), 200

        logger.info(
            "Buscando compra pela referência: %r",
            referencia
        )
        logger.info(
            "WEBHOOK CONSULTANDO BANCO: %s",
            db.engine.url.database
        )
            # solicita ao PostgreSQL um bloqueio da linha da compra enquanto a transação estiver aberta.
            # Isso ajuda a evitar que duas notificações simultâneas alterem a mesma compra ao mesmo tempo.
        compra =(Compra.query.filter_by(referencia=referencia).with_for_update().first())

        # Se não encontrou, encerra o processamento com segurança.
        if compra is None:
            logger.error(
                "Compra não encontrada: referência=%s, banco=%s",
                referencia,
                db.engine.url.database
                )

            return jsonify({
                "status": "compra_nao_encontrada",
                "referencia": referencia
            }), 200


        # Impede que o mesmo pagamento seja associado
        # a duas compras diferentes.
        outra_compra = Compra.query.filter_by(
            mercado_pago_id=str(payment_id)
        ).first()

        if outra_compra and outra_compra.id != compra.id:
            logger.error(
                "Pagamento %s associado a outra compra",
                payment_id
            )
            return jsonify({
                "status": "pagamento_ja_associado"
            }), 200

        # Não permite substituir o ID de pagamento
        # de uma compra por outro ID.
        if (
            compra.mercado_pago_id
            and compra.mercado_pago_id != str(payment_id)
        ):
            logger.error(
                "Compra %s já possui outro pagamento associado",
                compra.id
            )
            return jsonify({
                "status": "pagamento_divergente"
            }), 200

        # Se a compra já foi aprovada, não a reprocessa.
        if compra.status == "approved":
            if compra.mercado_pago_id == str(payment_id):
                return jsonify({
                    "status": "ja_processado",
                    "compra_id": compra.id
                }), 200

        # Registra outros estados, sem substituir uma
        # aprovação já confirmada por um estado inferior.
        if status_pagamento != "approved":
            if compra.status != "approved":
                compra.status = status_pagamento or "desconhecido"
                db.session.commit()

            return jsonify({
                "status": status_pagamento or "desconhecido",
                "compra_id": compra.id
            }), 200

        # Confere o valor e a moeda antes de aprovar a compra.
        try:
            valor_pago = Decimal(
                str(pagamento.get("transaction_amount"))
            ).quantize(Decimal("0.01"))

            valor_compra = Decimal(
                str(compra.valor_total)
            ).quantize(Decimal("0.01"))
        except Exception:
            logger.exception(
                "Valor inválido no pagamento %s",
                payment_id
            )
            return jsonify({
                "status": "valor_invalido"
            }), 200

        moeda = pagamento.get("currency_id")

        if moeda != "BRL" or valor_pago != valor_compra:
            logger.error(
                "Divergência no pagamento %s: "
                "valor_pago=%s, valor_compra=%s, moeda=%s",
                payment_id,
                valor_pago,
                valor_compra,
                moeda
            )

            logger.info(
                "VALIDACAO COMPRA: id=%s, status=%s, "
                "payment_id=%s, valor_pago=%s, "
                "valor_compra=%s, moeda=%s",
                compra.id,
                compra.status,
                payment_id,
                valor_pago,
                valor_compra,
                moeda
            )
            return jsonify({
                "status": "revisao_necessaria"
            }), 200

        # Salva a aprovação confirmada pela API.
        compra.status = "approved"
        compra.mercado_pago_id = str(payment_id)

        # Guarda os dados do pagador para a futura
        # implementação dos e-mails.
        pagador = pagamento.get("payer") or {}

        nome = " ".join(
            parte for parte in [
                pagador.get("first_name"),
                pagador.get("last_name")
            ]
            if parte
        ).strip()

        if nome:
            compra.nome_convidado = nome

        if pagador.get("email"):
            compra.email_convidado = pagador["email"]

        db.session.commit()

        logger.info(
            "COMPRA ATUALIZADA: id=%s, status=%s, "
            "mercado_pago_id=%s",
            compra.id,
            compra.status,
            compra.mercado_pago_id
        )

        return jsonify({
            "status": "approved",
            "compra_id": compra.id,
            "payment_id": str(payment_id)
        }), 200

    # inicio do teste duplicado do webhook do Mercado Pago para receber notificações de pagamento

    # except Exception:
    #     db.session.rollback()

    #     logger.exception(
    #         "Erro ao processar webhook do pagamento %s",
    #         payment_id
    #     )

    #     return jsonify({
    #         "erro": "Erro ao processar o pagamento"
    #     }), 500


    except IntegrityError:
        db.session.rollback()

        pagamento_existente = Compra.query.filter_by(
            mercado_pago_id=str(payment_id)
        ).first()

        if pagamento_existente:
            logger.warning(
                "Pagamento %s já registrado na compra %s. "
                "Notificação duplicada ou conflito de associação.",
                payment_id,
                pagamento_existente.id
            )

            return jsonify({
                "status": "pagamento_ja_registrado"
            }), 200

        logger.exception(
            "Erro de integridade ao processar pagamento %s",
            payment_id
        )

        return jsonify({
            "erro": "Erro de integridade no banco"
        }), 500

    except Exception:
        db.session.rollback()

        logger.exception(
            "Erro ao processar webhook do pagamento %s",
            payment_id
        )

        return jsonify({
            "erro": "Erro ao processar o pagamento"
        }), 500
    # fim do teste duplicado do webhook do Mercado Pago para receber notificações de pagamento

# fim webhook do Mercado Pago para receber notificações de pagamento