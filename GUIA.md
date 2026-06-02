# 📖 Guia Completo de Configuração — Discord Form Bot

Bot para avaliação de candidatos de formulários Google diretamente no Discord.

---

## Índice

1. [Estrutura do Projeto](#estrutura-do-projeto)
2. [Configuração no Google Cloud](#1-configuração-no-google-cloud)
3. [Preparação das Planilhas](#2-preparação-das-planilhas)
4. [Configuração do Discord Developer Portal](#3-configuração-do-discord-developer-portal)
5. [Instalação de Dependências](#4-instalação-de-dependências)
6. [Configurando o config.json](#5-configurando-o-configjson)
7. [Rodando o Bot](#6-rodando-o-bot)
8. [Exemplos de Output no Discord](#7-exemplos-de-output-no-discord)

---

## Estrutura do Projeto

```
discord_bot/
├── bot.py              # Ponto de entrada principal, slash commands
├── config_loader.py    # Carregamento e validação do config.json
├── sheets_manager.py   # Wrapper do gspread para Google Sheets
├── monitor.py          # Loop de monitoramento de novas respostas
├── config.json         # Configuração do bot (editar antes de rodar)
├── credentials.json    # Credenciais da Service Account (baixar do Google Cloud)
├── requirements.txt    # Dependências Python
└── bot.log             # Arquivo de log gerado automaticamente
```

---

## 1. Configuração no Google Cloud

### Passo 1 — Criar um Projeto

1. Acesse [https://console.cloud.google.com](https://console.cloud.google.com)
2. Clique em **"Selecionar projeto"** → **"Novo Projeto"**
3. Dê um nome (ex: `discord-form-bot`) e clique em **Criar**

### Passo 2 — Ativar as APIs necessárias

1. No menu lateral, vá em **"APIs e serviços"** → **"Biblioteca"**
2. Pesquise e ative **"Google Sheets API"** — clique em Ativar
3. Pesquise e ative **"Google Drive API"** — clique em Ativar

### Passo 3 — Criar uma Service Account

1. Vá em **"APIs e serviços"** → **"Credenciais"**
2. Clique em **"+ Criar credenciais"** → **"Conta de serviço"**
3. Preencha o nome (ex: `discord-bot-sa`) e clique em **Criar e continuar**
4. Em **"Conceder acesso"**, atribua a função **"Editor"** → clique em Continuar → Concluir

### Passo 4 — Baixar o credentials.json

1. Na lista de contas de serviço, clique na conta criada
2. Vá na aba **"Chaves"**
3. Clique em **"Adicionar chave"** → **"Criar nova chave"**
4. Selecione **JSON** e clique em **Criar**
5. O arquivo será baixado automaticamente — renomeie para **`credentials.json`**
6. Mova o arquivo para dentro da pasta `discord_bot/`

> ⚠️ **NUNCA** faça commit do `credentials.json` em repositórios públicos.
> Adicione-o ao `.gitignore`.

---

## 2. Preparação das Planilhas

### Como extrair o Sheet ID da URL

Abra a planilha no Google Sheets. A URL terá este formato:

```
https://docs.google.com/spreadsheets/d/[SHEET_ID_AQUI]/edit#gid=0
```

O valor entre `/d/` e `/edit` é o `sheet_id` que você coloca no `config.json`.

**Exemplo:**
```
URL:      https://docs.google.com/spreadsheets/d/1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgVE2upms/edit
sheet_id: 1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgVE2upms
```

### Compartilhar a planilha com a Service Account

1. Abra a planilha no Google Sheets
2. Clique em **"Compartilhar"** (botão no canto superior direito)
3. No campo de e-mail, cole o endereço da Service Account

   O e-mail está no `credentials.json`, no campo `"client_email"`. Exemplo:
   ```
   discord-bot-sa@meu-projeto-123456.iam.gserviceaccount.com
   ```

4. Selecione a permissão **"Editor"**
5. Desmarque a opção "Notificar pessoas" (opcional)
6. Clique em **"Compartilhar"**

> O bot criará automaticamente as colunas `AVALIACAO`, `AVALIADOR_ID` e `DATA_AVALIACAO`
> no final do cabeçalho da planilha na primeira vez que acessar.

---

## 3. Configuração do Discord Developer Portal

### Passo 1 — Criar a Aplicação

1. Acesse [https://discord.com/developers/applications](https://discord.com/developers/applications)
2. Clique em **"New Application"** → dê um nome → Criar

### Passo 2 — Criar o Bot

1. No menu lateral, clique em **"Bot"**
2. Clique em **"Add Bot"** → Confirme
3. Copie o **Token** (clique em "Reset Token" se necessário)
4. Cole o token no campo `"discord_token"` do `config.json`

### Passo 3 — Ativar os Privileged Intents necessários

Na aba **Bot**, role até **"Privileged Gateway Intents"** e ative:

| Intent | Motivo |
|--------|--------|
| **Server Members Intent** | Necessário para enviar DMs aos avaliadores |
| **Message Content Intent** | Necessário para leitura de mensagens (prefixo `!`) |

### Passo 4 — Gerar o Link de Convite

1. No menu lateral, clique em **"OAuth2"** → **"URL Generator"**
2. Em **Scopes**, selecione:
   - `bot`
   - `applications.commands`
3. Em **Bot Permissions**, selecione:
   - `Send Messages`
   - `Embed Links`
   - `Use Slash Commands`
   - `Read Message History`
   - `Add Reactions`
4. Copie a URL gerada, abra no navegador e convide o bot para o seu servidor

---

## 4. Instalação de Dependências

### Pré-requisitos

- Python 3.10 ou superior
- pip atualizado

```bash
# Atualizar pip (recomendado)
python -m pip install --upgrade pip

# Instalar todas as dependências
pip install -r requirements.txt
```

**Conteúdo do `requirements.txt`:**
```
discord.py>=2.3.0
gspread>=5.12.0
google-auth>=2.23.0
```

Ou instale manualmente:
```bash
pip install "discord.py>=2.3.0" "gspread>=5.12.0" "google-auth>=2.23.0"
```

---

## 5. Configurando o config.json

```json
{
  "discord_token": "SEU_TOKEN_DISCORD_AQUI",
  "google_credentials_file": "credentials.json",
  "check_interval_minutes": 5,
  "formularios": [
    {
      "nome": "estagio_2026",
      "sheet_id": "ID_DA_SUA_PLANILHA_1",
      "canal_id": 1234567890123456789,
      "descricao": "Processo seletivo de estágio 2026"
    },
    {
      "nome": "trainee_tech",
      "sheet_id": "ID_DA_SUA_PLANILHA_2",
      "canal_id": 9876543210987654321,
      "descricao": "Programa de trainee tecnologia"
    }
  ]
}
```

**Como obter o `canal_id`:**
1. No Discord, ative o **Modo Desenvolvedor**: Configurações → Avançado → Modo Desenvolvedor
2. Clique com botão direito no canal → **"Copiar ID"**

---

## 6. Rodando o Bot

```bash
# Entre na pasta do projeto
cd discord_bot

# Inicie o bot
python bot.py
```

O bot está funcionando quando você ver no terminal:
```
[INFO] Autenticação com Google Sheets realizada com sucesso.
[INFO] Slash commands sincronizados com o Discord.
[INFO] Bot online como NomeDoBot#1234 (ID: 123456789)
[INFO] Monitor iniciado. Verificando a cada 5.0 minutos.
```

---

## 7. Exemplos de Output no Discord

### `/formularios` — Listagem em Embed Azul

```
┌─────────────────────────────────────────────┐
│ 📋 Formulários Cadastrados             [Azul]│
├─────────────────────────────────────────────┤
│ estagio_2026                                │
│ 📝 Processo seletivo de estágio 2026        │
│ 🔑 Sheet ID: `1ABC123xyz_EXEMPLO_UM`        │
│ 📢 Canal: #triagem-estagio                  │
├─────────────────────────────────────────────┤
│ trainee_tech                                │
│ 📝 Programa de trainee tecnologia           │
│ 🔑 Sheet ID: `2DEF456uvw_EXEMPLO_DOIS`      │
│ 📢 Canal: #triagem-trainee                  │
└─────────────────────────────────────────────┘
  Use /selecionar [nome] para escolher um formulário.
```

---

### Alerta de Nova Resposta — Monitor Automático (Embed Amarelo + Botões)

```
┌─────────────────────────────────────────────────┐
│ 🆕 Nova Resposta — estagio_2026          [Amarelo]│
│ Um novo candidato aguarda avaliação.             │
├─────────────────────────────────────────────────┤
│ 📋 ID da Linha: 5                                │
├─────────────────────────────────────────────────┤
│ Nome Completo                                    │
│ João da Silva                                    │
├─────────────────────────────────────────────────┤
│ E-mail                                           │
│ joao.silva@email.com                             │
├─────────────────────────────────────────────────┤
│ Curso                                            │
│ Engenharia de Software                           │
├─────────────────────────────────────────────────┤
│ Semestre                                         │
│ 6º Semestre                                      │
├─────────────────────────────────────────────────┤
  Use os botões abaixo ou os comandos /aprovar e /reprovar
└─────────────────────────────────────────────────┘
  [ ✅ Aprovar ]  [ ❌ Reprovar ]
```

---

### Após clicar em "Reprovar" — Modal do Discord

```
╔═══════════════════════════════════════╗
║       Motivo da Reprovação            ║
╠═══════════════════════════════════════╣
║ Motivo                                ║
║ ┌─────────────────────────────────┐   ║
║ │ Perfil não atende aos requisitos│   ║
║ │ mínimos de experiência...       │   ║
║ └─────────────────────────────────┘   ║
╠═══════════════════════════════════════╣
║           [ Enviar ]  [ Cancelar ]    ║
╚═══════════════════════════════════════╝
```

---

### Mensagem editada após Reprovação (Embed Vermelho)

```
┌─────────────────────────────────────────────────┐
│ ❌ Candidatura Reprovada — estagio_2026   [Vermelho]│
├─────────────────────────────────────────────────┤
│ Linha 5 reprovada por @RecrutadorX.              │
│ Motivo: Perfil não atende aos requisitos mínimos │
│         de experiência...                        │
├─────────────────────────────────────────────────┤
  Avaliação registrada na planilha.
└─────────────────────────────────────────────────┘
```

---

### `/aprovar 5` — Embed Verde no canal

```
┌─────────────────────────────────────────────────┐
│ ✅ Candidatura Aprovada                   [Verde] │
├─────────────────────────────────────────────────┤
│ Formulário:  estagio_2026                        │
│ Linha ID:    5                                   │
│ Avaliador:   @RecrutadorX                        │
├─────────────────────────────────────────────────┤
  Aprovação registrada na planilha com sucesso.
└─────────────────────────────────────────────────┘
```

---

### DM enviada ao avaliador após aprovar

```
✅ Aprovação registrada!
Formulário: estagio_2026 | Linha: 5
```

---

### `/estatisticas` — Embed Azul com métricas

```
┌─────────────────────────────────────────────────┐
│ 📊 Estatísticas — estagio_2026            [Azul]  │
│ Processo seletivo de estágio 2026                │
├─────────────────────────────────────────────────┤
│ 📦 Total   │ ✅ Aprovados │ ❌ Reprovados │ ⏳ Pendentes│
│    42      │      18     │      12      │    12      │
├─────────────────────────────────────────────────┤
│ 📈 Distribuição                                  │
│ ✅ 42.9% | ❌ 28.6% | ⏳ 28.6%                    │
└─────────────────────────────────────────────────┘
```

---

### `/todos_estatisticas` — Relatório consolidado

```
┌─────────────────────────────────────────────────────┐
│ 📊 Relatório Consolidado — Todos os Formulários[Azul]│
├─────────────────────────────────────────────────────┤
│ 📋 estagio_2026                                     │
│ Total: 42 | ✅ 18 | ❌ 12 | ⏳ 12                    │
│ 📈 ✅42.9% | ❌28.6% | ⏳28.6%                       │
├─────────────────────────────────────────────────────┤
│ 📋 trainee_tech                                     │
│ Total: 27 | ✅ 15 | ❌ 8 | ⏳ 4                      │
│ 📈 ✅55.6% | ❌29.6% | ⏳14.8%                       │
├─────────────────────────────────────────────────────┤
│ ━━━━━━━━━━━━━━━━                                    │
│ TOTAL GERAL: 69 respostas                           │
│ ✅ 33 aprovados | ❌ 20 reprovados | ⏳ 16 pendentes  │
└─────────────────────────────────────────────────────┘
  Dados lidos em tempo real das planilhas Google.
```

---

## Dicas de Segurança e Produção

- Coloque `credentials.json` e `config.json` no `.gitignore`
- Para produção, prefira variáveis de ambiente ao invés de hardcodar o token no JSON
- Use um processo supervisor como `systemd`, `pm2` ou `supervisor` para manter o bot rodando
- Habilite rotação de logs ou use `logging.handlers.RotatingFileHandler` para evitar arquivos de log muito grandes
- Teste as permissões do bot nos canais antes de rodar em produção: ele precisa de "Enviar Mensagens" e "Incorporar Links"
