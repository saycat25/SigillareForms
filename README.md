# SigillareForms

Bot Discord para acompanhar respostas de formulários no Google Sheets e permitir avaliação por comandos e botões.

## Requisitos

- Python 3.10 ou superior
- Um aplicativo/bot do Discord com as permissões e intents necessárias
- Uma conta de serviço do Google com acesso às planilhas utilizadas

## Configuração local

1. Crie e ative um ambiente virtual Python.
2. Instale as dependências:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Copie `config.example.json` para `config.json`.
4. Preencha o token do bot, os IDs das planilhas e os IDs dos canais no arquivo local `config.json`.
5. Salve a credencial JSON da conta de serviço do Google como `credentials.json` na pasta do projeto e conceda acesso às planilhas para o e-mail da conta de serviço.
6. Inicie o bot:

   ```bash
   python bot.py
   ```

Os arquivos `config.json`, `credentials.json`, logs, estado do monitor e caches Python são ignorados pelo Git. Não os adicione manualmente ao repositório.

## Comandos

- `/formularios`: lista os formulários configurados.
- `/selecionar`: seleciona o formulário para consultar.
- `/estatisticas`: mostra totais de respostas aprovadas, reprovadas e pendentes.

## Segurança

- Nunca publique tokens do Discord ou chaves privadas do Google.
- Em caso de exposição de uma credencial, revogue-a no provedor e gere uma nova. Apenas apagar o arquivo do repositório não invalida a chave.
- Restrinja o acesso às planilhas e conceda à conta de serviço somente as permissões necessárias.
