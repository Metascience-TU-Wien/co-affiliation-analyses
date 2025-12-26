# Copyright © 2025 Christoph Schlager, TU Wien

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import requests
import structlog
from requests.adapters import HTTPAdapter, Retry
from tqdm import tqdm

_logger = structlog.getLogger(__name__)


ZENODO_API = "https://zenodo.org/api/records"
DEFAULT_TIMEOUT = 30.0
CHUNK_SIZE = 8192


@dataclass(frozen=True)
class ZenodoFile:
    name: str
    url: str
    size: int
    checksum: Optional[str] = None


def create_zenodo_session(
    *,
    total_retries: int = 5,
    backoff_factor: float = 1.0,
    timeout: float = DEFAULT_TIMEOUT,
) -> requests.Session:
    retry = Retry(
        total=total_retries,
        connect=total_retries,
        read=total_retries,
        status=total_retries,
        backoff_factor=backoff_factor,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET", "HEAD"}),
        respect_retry_after_header=True,
        raise_on_status=False,
    )

    adapter = HTTPAdapter(
        max_retries=retry,
        pool_connections=10,
        pool_maxsize=10,
    )

    session = requests.Session()
    session.headers.update({"User-Agent": "zenodo-downloader/1.0 (contact: you@example.com)"})

    session.mount("https://", adapter)
    session.mount("http://", adapter)

    # default timeout injection
    original_request = session.request

    def request_with_timeout(method: str, url: str, **kwargs: Any) -> requests.Response:
        kwargs.setdefault("timeout", timeout)
        return original_request(method, url, **kwargs)

    session.request = request_with_timeout

    return session


def fetch_record(session: requests.Session, record_id: str) -> Any:
    url = f"{ZENODO_API}/{record_id}"
    resp = session.get(url)
    resp.raise_for_status()
    return resp.json()


def parse_single_file(metadata: Any) -> ZenodoFile:
    files = metadata.get("files", [])

    if not files:
        raise RuntimeError("Zenodo record contains no files")

    if len(files) != 1:
        names = ", ".join(f["key"] for f in files)
        raise RuntimeError(
            "Zenodo record contains multiple files, but exactly one was expected.\n"
            f"Files: {names}"
        )

    entry = files[0]
    return ZenodoFile(
        name=entry["key"],
        url=entry["links"]["self"],
        size=int(entry.get("size", 0)),
        checksum=entry.get("checksum"),
    )


def compute_checksum(path: Path, algorithm: str) -> str:
    h = hashlib.new(algorithm)
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return f"{algorithm}:{h.hexdigest()}"


def download_zenodo_record(
    record_id: str,
    output_file_path: Path,
) -> Path:
    """
    Download a Zenodo record from Zenodo.

    This function assumes that the Zenodo record contains exactly one file.
    That file is downloaded and written to the given output file path.
    If the record contains zero or more than one file, an exception is raised.

    :param record_id: Zenodo record identifier
    :param output_file_path: Target file path where the downloaded file will be stored
    :return: Path to the downloaded file
    """

    session = create_zenodo_session()

    metadata = fetch_record(session, record_id)
    file = parse_single_file(metadata)

    output_file_path.parent.mkdir(parents=True, exist_ok=True)

    _logger.info(f"Downloading {file.name} from Zenodo to {output_file_path}")

    resp = session.get(file.url, stream=True)
    resp.raise_for_status()

    with (
        output_file_path.open("wb") as fh,
        tqdm(
            total=file.size,
            unit="B",
            unit_scale=True,
            unit_divisor=1024,
            desc=file.name,
            colour="cyan",
        ) as bar,
    ):
        for chunk in resp.iter_content(chunk_size=CHUNK_SIZE):
            if not chunk:
                continue
            fh.write(chunk)
            bar.update(len(chunk))

    if file.checksum:
        algo, _ = file.checksum.split(":", 1)
        actual = compute_checksum(output_file_path, algo)
        if actual != file.checksum:
            raise ValueError(
                f"Checksum mismatch for {file.name}\n"
                f" expected {file.checksum}\n"
                f" got      {actual}"
            )

    return output_file_path
