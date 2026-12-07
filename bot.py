import discord
from discord.ext import commands
from discord import app_commands
import logging
from datetime import datetime
from typing import Optional

from config_loader import ConfigLoader
from sheets_manager import SheetsManager
from monitor import Monitor

# Configuração de logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DiscordBot(commands.Bot):
    def __init__(self, config_loader: ConfigLoader, sheets_manager: SheetsManager):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        # Usando comandos de barra (tree) do discord.py
        super().__init__(command_prefix=commands.when_mentioned_or("!"), intents=intents)
        self.config_loader = config_loader
        self.sheets_manager = sheets_manager
        self.monitor = Monitor(self, config_loader, sheets_manager)

    async def setup_hook(self):
        # Esta função substitui a lógica de inicialização no on_ready
        await self.add_cog(FormCommands(self))
        await self.add_cog(EvaluationCommands(self))
        # Sincroniza os comandos de barra globalmente
        await self.tree.sync()
        logger.info("Comandos de barra sincronizados.")
        # Inicia o monitor
        self.monitor.start()

    async def on_ready(self):
        logger.info(f"Bot conectado como {self.user} (ID: {self.user.id})")

    async def on_interaction(self, interaction: discord.Interaction):
        if interaction.type == discord.InteractionType.component:
            custom_id = interaction.data.get("custom_id", "")
            if custom_id.startswith("approve_") or custom_id.startswith("reject_"):
                await self._handle_evaluation_button(interaction, custom_id)
        
        # Importante para processar comandos de barra
        await super().on_interaction(interaction)

    async def _handle_evaluation_button(self, interaction: discord.Interaction, custom_id: str):
        action, separator, payload = custom_id.partition("_")
        if not separator or action not in {"approve", "reject"}:
            await interaction.response.send_message("Ação de avaliação inválida.", ephemeral=True)
            return

        form_name, separator, raw_row_index = payload.rpartition("_")
        if not separator or not form_name:
            await interaction.response.send_message("Identificação do formulário inválida.", ephemeral=True)
            return

        try:
            row_index = int(raw_row_index)
        except ValueError:
            await interaction.response.send_message("Identificação da resposta inválida.", ephemeral=True)
            return

        form_config = self.config_loader.get_form_by_name(form_name)
        if not form_config:
            await interaction.response.send_message("Erro: Formulário não encontrado.", ephemeral=True)
            return

        try:
            worksheet = await self.sheets_manager.open_sheet(form_config["sheet_id"])
            header_map = await self.sheets_manager.get_header_map(worksheet)
            row_values = await self.sheets_manager.get_row_values(worksheet, row_index)
            
            avaliacao_col_idx = header_map.get("AVALIACAO", -1) - 1
            current_evaluation = row_values[avaliacao_col_idx] if avaliacao_col_idx >= 0 and avaliacao_col_idx < len(row_values) else None

            if current_evaluation:
                await interaction.response.send_message("Esta resposta já foi avaliada.", ephemeral=True)
                return

            evaluator_id = str(interaction.user.id)
            evaluation_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if action == "approve":
                await self.sheets_manager.update_evaluation_status(worksheet, row_index, "APROVADO", evaluator_id, evaluation_date)
                embed = discord.Embed(title="Candidato Aprovado!", color=discord.Color.green())
                embed.description = f"A resposta da linha {row_index} do formulário {form_name} foi aprovada por {interaction.user.display_name}."
                await interaction.response.edit_message(embed=embed, view=None)
                try:
                    await interaction.user.send(f"Você aprovou a resposta da linha {row_index} do formulário {form_name}.")
                except discord.HTTPException:
                    logger.debug("Não foi possível enviar a confirmação por mensagem privada.")
            elif action == "reject":
                class RejectModal(discord.ui.Modal, title="Motivo da Reprovação"):
                    reason = discord.ui.TextInput(label="Motivo", style=discord.TextStyle.paragraph, placeholder="Explique o motivo...", required=True, max_length=500)

                    def __init__(self, bot_instance, ws, idx, name, eid, edate):
                        super().__init__()
                        self.bot_instance = bot_instance
                        self.ws = ws
                        self.idx = idx
                        self.name = name
                        self.eid = eid
                        self.edate = edate

                    async def on_submit(self, modal_interaction: discord.Interaction):
                        rejection_reason = self.reason.value
                        status = f"REPROVADO (Motivo: {rejection_reason})"
                        await self.bot_instance.sheets_manager.update_evaluation_status(self.ws, self.idx, status, self.eid, self.edate)
                        embed = discord.Embed(title="Candidato Reprovado!", color=discord.Color.red())
                        embed.description = f"A resposta da linha {self.idx} do formulário {self.name} foi reprovada por {modal_interaction.user.display_name}. Motivo: {rejection_reason}"
                        await modal_interaction.response.edit_message(embed=embed, view=None)
                        try:
                            await modal_interaction.user.send(f"Você reprovou a resposta da linha {self.idx} do formulário {self.name}. Motivo: {rejection_reason}")
                        except: pass

                await interaction.response.send_modal(RejectModal(self, worksheet, row_index, form_name, evaluator_id, evaluation_date))

        except Exception as e:
            logger.error(f"Erro ao processar botão de avaliação: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("Ocorreu um erro ao processar sua solicitação.", ephemeral=True)

class FormCommands(commands.Cog):
    def __init__(self, bot: DiscordBot):
        self.bot = bot

    @app_commands.command(name="formularios", description="Lista todos os formulários configurados.")
    async def list_forms(self, interaction: discord.Interaction):
        embed = discord.Embed(title="Formulários Cadastrados", color=discord.Color.blue())
        forms = self.bot.config_loader.get_config()["formularios"]
        for form in forms:
            embed.add_field(name=form["nome"], value=form["descricao"], inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="selecionar", description="Define qual formulário você está avaliando.")
    @app_commands.describe(nome_do_form="O nome do formulário.")
    async def select_form(self, interaction: discord.Interaction, nome_do_form: str):
        form = self.bot.config_loader.get_form_by_name(nome_do_form)
        if form:
            self.bot.config_loader.set_user_form_context(interaction.user.id, nome_do_form)
            await interaction.response.send_message(f"Formulário `{nome_do_form}` selecionado.", ephemeral=True)
        else:
            await interaction.response.send_message(f"Formulário `{nome_do_form}` não encontrado.", ephemeral=True)

class EvaluationCommands(commands.Cog):
    def __init__(self, bot: DiscordBot):
        self.bot = bot

    @app_commands.command(name="estatisticas", description="Exibe estatísticas do formulário selecionado.")
    async def show_statistics(self, interaction: discord.Interaction):
        form_name = self.bot.config_loader.get_user_form_context(interaction.user.id)
        if not form_name:
            await interaction.response.send_message("Selecione um formulário primeiro com /selecionar.", ephemeral=True)
            return
        
        await interaction.response.defer(ephemeral=True)
        form_config = self.bot.config_loader.get_form_by_name(form_name)
        try:
            worksheet = await self.bot.sheets_manager.open_sheet(form_config["sheet_id"])
            all_records = await self.bot.sheets_manager.get_all_records(worksheet)
            total = len(all_records)
            approved = sum(1 for r in all_records if str(r.get("AVALIACAO", "")).startswith("APROVADO"))
            rejected = sum(1 for r in all_records if str(r.get("AVALIACAO", "")).startswith("REPROVADO"))
            pending = total - approved - rejected

            embed = discord.Embed(title=f"Estatísticas - {form_name}", color=discord.Color.blue())
            embed.add_field(name="Total", value=total, inline=False)
            embed.add_field(name="Aprovados", value=approved, inline=True)
            embed.add_field(name="Reprovados", value=rejected, inline=True)
            embed.add_field(name="Pendentes", value=pending, inline=True)
            await interaction.followup.send(embed=embed)
        except Exception as e:
            await interaction.followup.send(f"Erro ao buscar estatísticas: {e}")

async def main():
    config_loader = ConfigLoader()
    await config_loader.load_config()
    sheets_manager = SheetsManager(config_loader.get_config()["google_credentials_file"])
    await sheets_manager.authorize()
    bot = DiscordBot(config_loader, sheets_manager)
    async with bot:
        await bot.start(config_loader.get_config()["discord_token"])

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
