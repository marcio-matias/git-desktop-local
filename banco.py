import hashlib
from datetime import datetime
from pathlib import Path

import boto3


dynamodb = boto3.resource(
    "dynamodb",
    endpoint_url="http://localhost:8000",
    region_name="us-east-1",
    aws_access_key_id="local",
    aws_secret_access_key="local"
)

tabela = dynamodb.Table("GitDesktopLocal")


def gerar_chave(caminho):
    caminho_normalizado = str(Path(caminho).resolve()).lower()
    codigo = hashlib.sha256(caminho_normalizado.encode()).hexdigest()

    return f"REPOSITORIO#{codigo}"


def cadastrar_repositorio(nome, caminho):
    caminho_completo = str(Path(caminho).resolve())

    tabela.put_item(
        Item={
            "chave": gerar_chave(caminho_completo),
            "tipo": "repositorio",
            "nome": nome,
            "caminho": caminho_completo,
            "data_cadastro": datetime.now().isoformat(
                timespec="seconds"
            )
        }
    )


def listar_repositorios():
    resposta = tabela.scan()

    repositorios = [
        item
        for item in resposta.get("Items", [])
        if item.get("tipo") == "repositorio"
    ]

    return sorted(
        repositorios,
        key=lambda item: item["nome"].lower()
    )


def excluir_repositorio(chave):
    tabela.delete_item(
        Key={
            "chave": chave
        }
    )