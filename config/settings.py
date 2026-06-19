# config/settings.py
from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    """Configuracion del servicio 1 de partes (email-partes-ingestor).

    A diferencia del sv1 de albaranes (que delega TODO en un
    orquestador sv7), este sv1 de partes usa la cadena clasica y
    directa: por cada documento logico llama primero a sv2 (extraccion
    IA) y, con el resultado, a sv3 (persistencia + casado Sigrid).

    El buzon M365 actua como cola de trabajo: un email no leido con
    adjuntos esta pendiente; tras procesarse se mueve a Procesados o
    Errores.
    """

    # --------------------------------------------------------------- #
    # Buzon de Microsoft 365 via Microsoft Graph.
    # --------------------------------------------------------------- #
    mailbox_address: str = Field(..., alias="MAILBOX_ADDRESS")
    graph_key: str = Field(..., alias="GRAPH_KEY")
    graph_timeout_s: int = Field(60, alias="GRAPH_TIMEOUT_S")

    source_folder: str = Field("inbox", alias="SOURCE_FOLDER")
    folder_procesados: str = Field("Procesados", alias="FOLDER_PROCESADOS")
    folder_errores: str = Field("Errores", alias="FOLDER_ERRORES")

    # Procesados/Errores como SUBcarpetas de la carpeta origen (True) o
    # en la raiz del buzon (False).
    nest_folders_under_source: bool = Field(
        True, alias="NEST_FOLDERS_UNDER_SOURCE"
    )
    # Crear la carpeta origen si no existe (solo aplica cuando SOURCE_FOLDER
    # es un displayName, no un nombre conocido como 'inbox'). Por defecto
    # False: la origen debe preexistir y solo se verifica.
    create_source_if_missing: bool = Field(
        False, alias="CREATE_SOURCE_IF_MISSING"
    )

    poll_interval_s: int = Field(60, alias="POLL_INTERVAL_S")
    max_emails: int = Field(10, alias="MAX_EMAILS")
    max_attachment_mb: int = Field(25, alias="MAX_ATTACHMENT_MB")

    # --------------------------------------------------------------- #
    # Servicio 2 (extractor IA de partes).
    # --------------------------------------------------------------- #
    sv2_base_url: str = Field("http://127.0.0.1:8010", alias="SV2_BASE_URL")
    sv2_extract_path: str = Field(
        "/v1/partes/extract",
        alias="SV2_EXTRACT_PATH",
    )
    sv2_timeout_s: int = Field(300, alias="SV2_TIMEOUT_S")

    # --------------------------------------------------------------- #
    # Servicio 3 (persistencia + casado Sigrid).
    # --------------------------------------------------------------- #
    sv3_base_url: str = Field("http://127.0.0.1:8011", alias="SV3_BASE_URL")
    sv3_persist_path: str = Field(
        "/v1/partes/persist",
        alias="SV3_PERSIST_PATH",
    )
    sv3_timeout_s: int = Field(120, alias="SV3_TIMEOUT_S")

    # --------------------------------------------------------------- #
    # Logging y meta.
    # --------------------------------------------------------------- #
    log_level: str = Field("INFO", alias="LOG_LEVEL")
    log_dir: str = Field("logs", alias="LOG_DIR")
    service_version: str = Field("1.0.0", alias="SERVICE_VERSION")

    model_config = SettingsConfigDict(
        env_file=_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )
