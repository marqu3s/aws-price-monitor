# Amazon Price Monitor

Monitor de precos da Amazon que envia alertas por email quando o preco fica abaixo do valor alvo.

## Requisitos

### Sistema
- Python 3.8+
- Chromium browser
- Chromedriver

### Instalacao do Chromium e Chromedriver (Linux/Ubuntu)

```bash
# Instalar Chromium
sudo apt update
sudo apt install chromium-browser chromium-driver
```

### Python

```bash
# Criar ambiente virtual
python3 -m venv .venv

# Ativar ambiente virtual
source .venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

## Configuracao

### 1. Arquivo .env

Crie um arquivo `.env` na raiz do projeto:

```env
# Email para receber os alertas
NOTIFY_EMAIL=seu@email.com

# Configuracoes do servidor SMTP (Gmail example)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=seu@email.com
SMTP_PASSWORD=sua_senha_de_app

# (Opcional) Caminhos personalizados
# CHROMIUM_PATH=/usr/bin/chromium-browser
# CHROMEDRIVER_PATH=/usr/bin/chromedriver
```

**Nota**: Para Gmail, voce precisa criar uma "Senha de App":
1. Acesse sua conta Google > Seguranca
2. Ative a verificacao em 2 etapas
3. Pesquise "Senhas de App" e crie uma nova

### 2. Arquivo config.json

Defina os produtos a monitorar:

```json
[
    {
        "name": "Nome do Produto",
        "url": "https://www.amazon.com.br/dp/ASIN",
        "target_price": 100.00
    }
]
```

Exemplo:
```json
[
    {
        "name": "Chocolate Snickers",
        "url": "https://www.amazon.com.br/dp/B08XYZ12345",
        "target_price": 5.00
    },
    {
        "name": "Licor Cointreau",
        "url": "https://www.amazon.com.br/dp/B08ABC98765",
        "target_price": 150.00
    }
]
```

## Uso

```bash
# Ativar ambiente virtual (se ainda nao ativo)
source .venv/bin/activate

# Executar o monitor
python monitor_all.py
```

O script ira:
1. Verificar o preco de cada produto no config.json
2. Comparar com o preco alvo
3. Enviar email se o preco estiver abaixo do alvo

## Estrutura do Projeto

```
amz-price-monitor/
├── config.json      # Produtos para monitorar
├── .env             # Variaveis de ambiente
├── requirements.txt # Dependencias Python
├── monitor_all.py   # Script principal
├── scraper.py       # Modulo de scraping
├── tests/           # Testes automatizados
└── README.md        # Este arquivo
```

## Testes

```bash
# Instalar dependencias de desenvolvimento (inclui pytest)
pip install -r requirements-dev.txt

# Rodar a suite de testes
pytest
```

Os testes cobrem a extracao de precos, envio de email e a logica de comparacao com o preco alvo, usando o driver do Selenium mockado (nao abrem navegador nem acessam a Amazon de verdade).

## Solucao de Problemas

### CAPTCHA
Se a Amazon mostrar CAPTCHA, tente:
- Usar headless=False temporariamente para ver o que esta acontecendo
- Usar uma VPN
- Ajustar o user-agent

### Chromedriver nao encontrado
Defina os caminhos explicitamente no .env:
```
CHROMIUM_PATH=/usr/bin/chromium-browser
CHROMEDRIVER_PATH=/usr/bin/chromedriver
```
