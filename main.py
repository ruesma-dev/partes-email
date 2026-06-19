# main.py
from __future__ import annotations

import logging
from pathlib import Path

from application.pipelines.polling_pipeline import PollingPipeline
from config.logging_config import configure_logging
from config.settings import Settings
from infrastructure.document.pdf_page_splitter import PdfPageSplitter
from infrastructure.graph.mail_client import GraphMailClient
from infrastructure.graph.token_provider import GraphTokenProvider
from infrastructure.http.extraction_http_client import ExtractionHttpClient
from infrastructure.http.persistence_http_client import PersistenceHttpClient

logger = logging.getLogger(__name__)


def main() -> int:
    settings = Settings()
    configure_logging(Path(settings.log_dir), settings.log_level)

    logger.info("Arranque email-partes-ingestor (cadena directa sv2 -> sv3)")
    logger.info(
        "mailbox=%s poll=%ss source_folder=%s",
        settings.mailbox_address,
        settings.poll_interval_s,
        settings.source_folder,
    )
    logger.info(
        "sv2=%s%s  sv3=%s%s",
        settings.sv2_base_url,
        settings.sv2_extract_path,
        settings.sv3_base_url,
        settings.sv3_persist_path,
    )

    token_provider = GraphTokenProvider(
        settings.graph_key,
        timeout_s=settings.graph_timeout_s,
    )
    mailbox = GraphMailClient(
        token_provider=token_provider,
        timeout_s=settings.graph_timeout_s,
    )

    extractor = ExtractionHttpClient(
        base_url=settings.sv2_base_url,
        extract_path=settings.sv2_extract_path,
        timeout_s=settings.sv2_timeout_s,
    )
    persistence = PersistenceHttpClient(
        base_url=settings.sv3_base_url,
        persist_path=settings.sv3_persist_path,
        timeout_s=settings.sv3_timeout_s,
    )

    PollingPipeline(
        mailbox=mailbox,
        extractor=extractor,
        persistence=persistence,
        pdf_splitter=PdfPageSplitter(),
    ).run_forever(settings)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
