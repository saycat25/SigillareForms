import gspread
from google.oauth2.service_account import Credentials
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class SheetsManager:
    def __init__(self, credentials_file: str):
        self.credentials_file = credentials_file
        self.gc: Optional[gspread.Client] = None

    async def authorize(self) -> None:
        try:
            scope = [
                "https://spreadsheets.google.com/feeds",
                "https://www.googleapis.com/auth/drive"
            ]
            creds = Credentials.from_service_account_file(self.credentials_file, scopes=scope)
            self.gc = gspread.authorize(creds)
            logger.info("Autorização do Google Sheets bem-sucedida.")
        except Exception as e:
            logger.error(f"Erro ao autorizar Google Sheets: {e}")
            raise

    async def open_sheet(self, sheet_id: str) -> gspread.Worksheet:
        if not self.gc:
            await self.authorize()
        try:
            spreadsheet = self.gc.open_by_key(sheet_id)
            worksheet = spreadsheet.get_worksheet(0) # Abre a primeira aba (índice 0) independente do nome
            logger.info(f"Planilha {sheet_id} aberta com sucesso (Aba: {worksheet.title}).")
            await self._ensure_columns_exist(worksheet)
            return worksheet
        except gspread.exceptions.SpreadsheetNotFound:
            logger.error(f"Planilha com ID {sheet_id} não encontrada.")
            raise
        except gspread.exceptions.WorksheetNotFound:
            logger.error(f"Aba 'Respostas do Formulário 1' não encontrada na planilha {sheet_id}.")
            raise
        except Exception as e:
            logger.error(f"Erro ao abrir planilha {sheet_id}: {e}")
            raise

    async def _ensure_columns_exist(self, worksheet: gspread.Worksheet) -> None:
        headers = worksheet.row_values(1)
        required_columns = ["AVALIACAO", "AVALIADOR_ID", "DATA_AVALIACAO"]
        columns_to_add = [col for col in required_columns if col not in headers]

        if columns_to_add:
            logger.info(f"Adicionando colunas {columns_to_add} à planilha {worksheet.title}.")
            # Encontra a próxima coluna vazia para adicionar
            next_col_index = len(headers) + 1
            for col_name in columns_to_add:
                worksheet.update_cell(1, next_col_index, col_name)
                next_col_index += 1
            logger.info(f"Colunas {columns_to_add} adicionadas com sucesso.")
        else:
            logger.info("Todas as colunas obrigatórias já existem na planilha.")

    async def get_all_records(self, worksheet: gspread.Worksheet) -> List[Dict[str, Any]]:
        try:
            records = worksheet.get_all_records()
            return records
        except Exception as e:
            logger.error(f"Erro ao obter registros da planilha {worksheet.title}: {e}")
            raise

    async def get_row_values(self, worksheet: gspread.Worksheet, row_index: int) -> List[str]:
        try:
            return worksheet.row_values(row_index)
        except Exception as e:
            logger.error(f"Erro ao obter valores da linha {row_index} da planilha {worksheet.title}: {e}")
            raise

    async def update_evaluation_status(self, worksheet: gspread.Worksheet, row_index: int, status: str, evaluator_id: str, date: str) -> None:
        try:
            headers = worksheet.row_values(1)
            avaliacao_col = headers.index("AVALIACAO") + 1
            avaliador_id_col = headers.index("AVALIADOR_ID") + 1
            data_avaliacao_col = headers.index("DATA_AVALIACAO") + 1

            worksheet.update_cell(row_index, avaliacao_col, status)
            worksheet.update_cell(row_index, avaliador_id_col, evaluator_id)
            worksheet.update_cell(row_index, data_avaliacao_col, date)
            logger.info(f"Status de avaliação atualizado para a linha {row_index} na planilha {worksheet.title}.")
        except Exception as e:
            logger.error(f"Erro ao atualizar status de avaliação para a linha {row_index}: {e}")
            raise

    async def get_row_count(self, worksheet: gspread.Worksheet) -> int:
        try:
            return len(worksheet.get_all_values())
        except Exception as e:
            logger.error(f"Erro ao obter número de linhas da planilha {worksheet.title}: {e}")
            raise

    async def get_header_map(self, worksheet: gspread.Worksheet) -> Dict[str, int]:
        try:
            headers = worksheet.row_values(1)
            return {header: i + 1 for i, header in enumerate(headers)}
        except Exception as e:
            logger.error(f"Erro ao obter cabeçalhos da planilha {worksheet.title}: {e}")
            raise
