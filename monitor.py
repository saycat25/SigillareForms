import asyncio
import logging
import json
import os
from datetime import datetime
from typing import Dict, Any, List

import discord
from discord.ext import tasks

logger = logging.getLogger(__name__)

STATE_FILE = "monitor_state.json"

class Monitor:
    def __init__(self, bot, config_loader, sheets_manager):
        self.bot = bot
        self.config_loader = config_loader
        self.sheets_manager = sheets_manager
        self._interval = self.config_loader.get_config()["check_interval_minutes"]
        self.last_processed_rows = self._load_state()

    def _load_state(self) -> Dict[str, int]:
        if os.path.exists(STATE_FILE):
            try:
                with open(STATE_FILE, "r") as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def _save_state(self):
        with open(STATE_FILE, "w") as f:
            json.dump(self.last_processed_rows, f)

    def start(self):
        self.check_new_responses.change_interval(minutes=self._interval)
        self.check_new_responses.start()

    @tasks.loop(minutes=1)
    async def check_new_responses(self):
        logger.info("Verificando novas respostas...")
        config = self.config_loader.get_config()
        
        for form_config in config["formularios"]:
            form_name = form_config["nome"]
            sheet_id = form_config["sheet_id"]
            
            try:
                worksheet = await self.sheets_manager.open_sheet(sheet_id)
                all_records = await self.sheets_manager.get_all_records(worksheet)
                
                # Número total de respostas atuais
                current_count = len(all_records)
                
                # Se é a primeira vez vendo este formulário, marca o estado atual e pula
                if form_name not in self.last_processed_rows:
                    logger.info(f"Primeira execução para {form_name}. Ignorando {current_count} respostas existentes.")
                    self.last_processed_rows[form_name] = current_count
                    self._save_state()
                    continue

                last_count = self.last_processed_rows[form_name]

                # Se houver novas linhas (o count aumentou)
                if current_count > last_count:
                    # Processa apenas as novas linhas (do last_count até o fim)
                    for i in range(last_count, current_count):
                        record = all_records[i]
                        row_index = i + 2 # +1 para header, +1 para 0-index
                        
                        # Só envia alerta se ainda não estiver avaliado (segurança extra)
                        if "AVALIACAO" in record and not record["AVALIACAO"]:
                            await self._send_alert(form_config, record, row_index)
                    
                    # Atualiza o estado
                    self.last_processed_rows[form_name] = current_count
                    self._save_state()
                
                # Caso o número de linhas tenha diminuído (limpeza na planilha), reseta o contador
                elif current_count < last_count:
                    self.last_processed_rows[form_name] = current_count
                    self._save_state()

            except Exception as e:
                logger.error(f"Erro no formulário {form_name}: {e}")

    async def _send_alert(self, form_config, record, row_index):
        channel = self.bot.get_channel(form_config["canal_id"])
        if not channel:
            logger.error(f"Canal {form_config['canal_id']} não encontrado.")
            return

        embed = discord.Embed(
            title=f"Nova Resposta - {form_config['nome']}",
            description=f"Aguardando avaliação (Linha: {row_index})",
            color=discord.Color.yellow()
        )

        count = 0
        for key, value in record.items():
            if key not in ["AVALIACAO", "AVALIADOR_ID", "DATA_AVALIACAO"] and count < 20:
                val = str(value)[:1021] + "..." if len(str(value)) > 1024 else str(value)
                embed.add_field(name=key, value=val or "-", inline=True)
                count += 1

        view = discord.ui.View(timeout=None)
        view.add_item(discord.ui.Button(label="Aprovar", style=discord.ButtonStyle.success, custom_id=f"approve_{form_config['nome']}_{row_index}"))
        view.add_item(discord.ui.Button(label="Reprovar", style=discord.ButtonStyle.danger, custom_id=f"reject_{form_config['nome']}_{row_index}"))

        await channel.send(embed=embed, view=view)

    @check_new_responses.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()
