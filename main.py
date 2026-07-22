# main.py
from __future__ import annotations

import logging
from pathlib import Path

from application.pipelines.polling_pipeline import PollingPipeline
from config.logging_config import configure_logging
from config.settings import Settings
from infrastructure.azure.blob_cliente import BlobCliente
from infrastructure.azure.cola_cliente import ColaCliente
from infrastructure.azure.credenciales import build_credential
from infrastructure.document.pdf_page_splitter import PdfPageSplitter
from infrastructure.graph.mail_client import GraphMailClient
from infrastructure.graph.token_provider import GraphTokenProvider
from infrastructure.http.extraction_http_client import ExtractionHttpClient
from infrastructure.http.http_chain_sink import HttpChainSink
from infrastructure.http.persistence_http_client import PersistenceHttpClient
from infrastructure.queue.blob_queue_sink import BlobQueueSink

logger = logging.getLogger(__name__)


def main() -> int:
    settings = Settings()
    configure_logging(Path(settings.log_dir), settings.log_level)

    logger.info("Arranque email-partes-ingestor (poller -> pipeline de colas)")
    logger.info(
        "mailbox=%s poll=%ss source_folder=%s",
        settings.mailbox_address,
        settings.poll_interval_s,
        settings.source_folder,
    )
    logger.info("sink_mode=%s", settings.sink_mode)
    if settings.sink_mode == "queue":
        logger.info(
            "blob=%s cola=%s/%s container=%s",
            settings.blobs_account_url,
            settings.colas_account_url,
            settings.cola_extraccion,
            settings.blob_input_container,
        )
    else:
        logger.info(
            "sv2=%s%s sv3=%s%s",
            settings.sv2_base_url, settings.sv2_extract_path,
            settings.sv3_base_url, settings.sv3_persist_path,
        )

    # --- Graph (lectura del buzon) --- #
    token_provider = GraphTokenProvider(
        settings.graph_key,
        timeout_s=settings.graph_timeout_s,
    )
    mailbox = GraphMailClient(
        token_provider=token_provider,
        timeout_s=settings.graph_timeout_s,
    )

    # --- Salida: queue (PROD) o cadena HTTP sv2->sv3 (LOCAL) --- #
    if settings.sink_mode == "http":
        # Modo local: sin Azure (ni credencial, ni Blob, ni Storage Queue).
        if not settings.sv2_base_url or not settings.sv3_base_url:
            raise SystemExit(
                "SINK_MODE=http requiere SV2_BASE_URL y SV3_BASE_URL."
            )
        sink = HttpChainSink(
            extraction_client=ExtractionHttpClient(
                base_url=settings.sv2_base_url,
                extract_path=settings.sv2_extract_path,
                timeout_s=settings.http_sink_timeout_s,
            ),
            persistence_client=PersistenceHttpClient(
                base_url=settings.sv3_base_url,
                persist_path=settings.sv3_persist_path,
                timeout_s=settings.http_sink_timeout_s,
            ),
        )
    else:
        if not settings.blobs_account_url or not settings.colas_account_url:
            raise SystemExit(
                "SINK_MODE=queue requiere BLOBS_ACCOUNT_URL y COLAS_ACCOUNT_URL."
            )
        credential = build_credential()
        blob = BlobCliente(settings.blobs_account_url, credential)
        cola = ColaCliente(settings.colas_account_url, credential)
        sink = BlobQueueSink(
            blob=blob,
            cola=cola,
            input_container=settings.blob_input_container,
            cola_extraccion=settings.cola_extraccion,
        )

    PollingPipeline(
        mailbox=mailbox,
        sink=sink,
        pdf_splitter=PdfPageSplitter(),
    ).run_forever(settings)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
