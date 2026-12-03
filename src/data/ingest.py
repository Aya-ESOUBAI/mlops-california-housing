import hashlib
import logging
from datetime import datetime, timezone
from pathlib import Path

from sklearn.datasets import fetch_california_housing


LOGGER = logging.getLogger("data.ingest")
TARGET_COLUMN = "MedHouseVal"
FEATURE_COLUMNS = [
    "MedInc",
    "HouseAge",
    "AveRooms",
    "AveBedrms",
    "Population",
    "AveOccup",
    "Latitude",
    "Longitude",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_expected_checksum(checksum_path: Path) -> str | None:
    if not checksum_path.exists():
        return None
    for line in checksum_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("SHA256 "):
            return line.split(maxsplit=1)[1].strip()
    return None


def ingest(raw_dir: Path) -> tuple[Path, str]:
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / "california_housing.csv"
    checksum_path = raw_dir / "CHECKSUMS.txt"

    if raw_path.exists():
        actual = sha256_file(raw_path)
        expected = read_expected_checksum(checksum_path)
        if expected is not None and actual != expected:
            raise RuntimeError(
                f"Integrity check failed for {raw_path}: expected {expected}, got {actual}"
            )
        if checksum_path.exists():
            checksum_text = checksum_path.read_text(encoding="utf-8")
            if "Downloaded " not in checksum_text:
                checksum_text += f"Downloaded {datetime.now(timezone.utc).isoformat()}\n"
                checksum_path.write_text(checksum_text, encoding="utf-8")
        LOGGER.info("Existing raw dataset verified: %s (SHA256=%s)", raw_path, actual)
        return raw_path, actual

    LOGGER.info("Downloading California Housing through Scikit-learn...")
    housing = fetch_california_housing(as_frame=True)
    frame = housing.frame.copy()
    frame.to_csv(raw_path, index=False)
    actual = sha256_file(raw_path)
    checksum_path.write_text(
        f"SHA256 {actual}\n"
        f"Downloaded {datetime.now(timezone.utc).isoformat()}\n"
        f"Source https://scikit-learn.org/stable/datasets/real_world.html#california-housing-dataset\n",
        encoding="utf-8",
    )
    LOGGER.info("Raw dataset written: %s (rows=%d, SHA256=%s)", raw_path, len(frame), actual)
    return raw_path, actual


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    project_root = Path(__file__).resolve().parents[2]
    ingest(project_root / "data" / "raw")


if __name__ == "__main__":
    main()
