import json
import os
from typing import Dict, Any, Optional

class ConfigLoader:
    def __init__(self, config_path: str = 'config.json'):
        self.config_path = config_path
        self._config: Optional[Dict[str, Any]] = None
        self.user_form_context: Dict[int, str] = {}

    async def load_config(self) -> None:
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"Arquivo de configuração não encontrado: {self.config_path}")

        with open(self.config_path, 'r', encoding='utf-8') as f:
            self._config = json.load(f)
        
        self._validate_config()

    def _validate_config(self) -> None:
        required_keys = ["discord_token", "google_credentials_file", "check_interval_minutes", "formularios"]
        if not all(key in self._config for key in required_keys):
            raise ValueError("Configuração inválida: chaves obrigatórias ausentes.")

        if not isinstance(self._config["formularios"], list) or not self._config["formularios"]:
            raise ValueError("Configuração inválida: 'formularios' deve ser uma lista não vazia.")

        for form in self._config["formularios"]:
            form_keys = ["nome", "sheet_id", "canal_id", "descricao"]
            if not all(key in form for key in form_keys):
                raise ValueError(f"Configuração inválida: formulário com chaves ausentes: {form}")
            if not isinstance(form["canal_id"], int):
                raise ValueError(f"Configuração inválida: 'canal_id' deve ser um inteiro para o formulário {form['nome']}")

    def get_config(self) -> Dict[str, Any]:
        if self._config is None:
            raise RuntimeError("Configuração não carregada. Chame load_config() primeiro.")
        return self._config

    def get_form_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        if self._config is None:
            return None
        for form in self._config["formularios"]:
            if form["nome"] == name:
                return form
        return None

    def set_user_form_context(self, user_id: int, form_name: str) -> None:
        self.user_form_context[user_id] = form_name

    def get_user_form_context(self, user_id: int) -> Optional[str]:
        return self.user_form_context.get(user_id)

    def get_all_form_names(self) -> list[str]:
        if self._config is None:
            return []
        return [form["nome"] for form in self._config["formularios"]]
