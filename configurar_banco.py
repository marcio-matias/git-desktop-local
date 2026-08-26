import boto3
from botocore.exceptions import ClientError

dynamodb = boto3.resource(
    "dynamodb",
    endpoint_url="http://localhost:8000",
    region_name="us-east-1",
    aws_access_key_id="local",
    aws_secret_access_key="local"
)

nome_tabela = "GitDesktopLocal"

try:
    tabela = dynamodb.Table(nome_tabela)
    tabela.load()
    print(f"A tabela {nome_tabela} já existe.")

except ClientError as erro:
    codigo = erro.response["Error"]["Code"]

    if codigo != "ResourceNotFoundException":
        raise

    tabela = dynamodb.create_table(
        TableName=nome_tabela,
        KeySchema=[
            {
                "AttributeName": "chave",
                "KeyType": "HASH"
            }
        ],
        AttributeDefinitions=[
            {
                "AttributeName": "chave",
                "AttributeType": "S"
            }
        ],
        BillingMode="PAY_PER_REQUEST"
    )

    tabela.wait_until_exists()
    print(f"A tabela {nome_tabela} foi criada.")

print("Banco chave-valor configurado com sucesso.")