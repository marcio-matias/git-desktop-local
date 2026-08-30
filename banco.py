import hashlib
from datetime import datetime
from pathlib import Path

import boto3
from botocore.exceptions import ClientError


dynamodb = boto3.resource(
    "dynamodb",
    endpoint_url="http://localhost:8000",
    region_name="us-east-1",
    aws_access_key_id="local",
    aws_secret_access_key="local"
)

tabela = dynamodb.Table("GitDesktopLocal")


def garantir_tabela():
    """Cria a tabela na primeira execução, se ela ainda não existir."""
    try:
        tabela.load()
    except ClientError as erro:
        codigo = erro.response.get("Error", {}).get("Code")
        if codigo != "ResourceNotFoundException":
            raise

        criada = dynamodb.create_table(
            TableName="GitDesktopLocal",
            KeySchema=[{"AttributeName": "chave", "KeyType": "HASH"}],
            AttributeDefinitions=[
                {"AttributeName": "chave", "AttributeType": "S"}
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        criada.wait_until_exists()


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
