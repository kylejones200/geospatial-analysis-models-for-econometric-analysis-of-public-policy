"""Command line entry point: reproduce the article's tract counts, Moran's I, ranking and maps."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from geopolicy.config import (
    ASTHMA_COL,
    CACHE_DIR,
    DATA_DIR,
    DENSITY_FIGURE,
    FIGURE_DIR,
    OUTPUT_LOG,
    POLLUTION_COL,
    POLLUTION_FIGURE,
    POP_DENSITY_COL,
    PRIORITY_FIGURE,
    REPO_ROOT,
    TRACT_ID_COL,
    AnalysisConfig,
    LayerConfig,
)
from geopolicy.data import fetch_layers, has_all_layers, load_tracts, read_source, read_stations
from geopolicy.plotting import plot_density, plot_pollution, plot_priority
from geopolicy.spatial import add_priority_score, compute_morans_i, select_top_tracts

LOG_FORMAT = "%(message)s"  # bare report lines, no timestamps, so output.log is reproducible
PREVIEW_ROWS = 5  # rows shown by the article's head() call

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser; defaults come from the config dataclasses.

    Returns:
        Configured parser.
    """
    defaults = AnalysisConfig()
    parser = argparse.ArgumentParser(
        prog="geopolicy",
        description="CalEnviroScreen San Diego tracts: Moran's I on PM2.5 and fleet-EV priority.",
    )
    parser.add_argument(
        "command",
        nargs="?",
        choices=("run", "fetch"),
        default="run",
        help="run: analysis and maps (default); fetch: rebuild data/ from CalEnviroScreen 5.0",
    )
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR, help="San Diego layer folder")
    parser.add_argument("--cache-dir", type=Path, default=CACHE_DIR, help="download cache")
    parser.add_argument("--figure-dir", type=Path, default=FIGURE_DIR, help="map output folder")
    parser.add_argument("--no-figures", action="store_true", help="skip writing the maps")
    parser.add_argument("--top-n", type=int, default=defaults.top_n, help="tracts to report")
    parser.add_argument(
        "--output-log",
        type=Path,
        default=OUTPUT_LOG,
        help=f"file that receives a copy of every reported line (default: {OUTPUT_LOG.name})",
    )
    return parser


def configure_logging(output_log: Path) -> logging.FileHandler:
    """Send report lines to stdout and to ``output_log`` (rewritten each run).

    Library warnings use the ``warnings`` module and go to stderr, so they stay
    out of the file.

    Args:
        output_log: File that receives a copy of every reported line.

    Returns:
        The file handler, for the caller to remove and close when the run ends.
    """
    output_log.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(output_log, mode="w", encoding="utf-8")
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    logging.basicConfig(
        level=logging.INFO,
        format=LOG_FORMAT,
        handlers=[logging.StreamHandler(sys.stdout), file_handler],
    )
    root = logging.getLogger()
    if file_handler not in root.handlers:  # basicConfig is a no-op once root has handlers
        root.addHandler(file_handler)
        root.setLevel(logging.INFO)
    return file_handler


def display_path(path: Path) -> Path:
    """Show a path relative to the repository root when it lies inside it.

    Args:
        path: Path to report.

    Returns:
        ``path`` relative to ``REPO_ROOT``, or unchanged when outside it.
    """
    resolved = path.resolve()
    return resolved.relative_to(REPO_ROOT) if resolved.is_relative_to(REPO_ROOT) else path


def main(argv: list[str] | None = None) -> int:
    """Parse arguments, configure logging, and run the chosen command.

    Args:
        argv: Arguments (defaults to ``sys.argv[1:]``).

    Returns:
        Process exit code.
    """
    args = build_parser().parse_args(argv)
    file_handler = configure_logging(args.output_log)
    try:
        return run(args)
    finally:
        logging.getLogger().removeHandler(file_handler)
        file_handler.close()


def run(args: argparse.Namespace) -> int:
    """Run the chosen command with parsed arguments.

    Args:
        args: Output of :func:`build_parser`'s ``parse_args``.

    Returns:
        Process exit code.
    """
    if args.command == "fetch" or not has_all_layers(args.data_dir):
        n_written = fetch_layers(args.data_dir, args.cache_dir, LayerConfig())
        logger.info("wrote %d San Diego tracts to %s", n_written, display_path(args.data_dir))
        if args.command == "fetch":
            return 0

    config = AnalysisConfig(top_n=args.top_n)
    source = read_source(args.data_dir)
    logger.info("Data source: %s", source.get("source"))
    logger.info("Portal: %s", source.get("portal"))
    logger.info("Tracts: %s", source.get("n_tracts"))

    tracts, n_tracts, n_missing = load_tracts(args.data_dir)
    logger.info("tracts: %d; tracts missing a score input: %d", n_tracts, n_missing)
    preview = tracts[[TRACT_ID_COL, POP_DENSITY_COL, ASTHMA_COL, POLLUTION_COL]]
    logger.info("%s", preview.head(PREVIEW_ROWS).to_string())

    moran = compute_morans_i(tracts, POLLUTION_COL, config.weights_transform)
    logger.info("Moran's I (PM2.5): %.4f, p-value: %.4g", moran.statistic, moran.p_value)

    scored = add_priority_score(tracts)
    top = select_top_tracts(scored, config.top_n)
    logger.info("")
    logger.info("Top tracts for fleet-EV community impact:")
    logger.info("%s", top.to_string(index=False))

    if not args.no_figures:
        stations = read_stations(args.data_dir)
        paths = (
            plot_density(tracts, args.figure_dir / DENSITY_FIGURE, config),
            plot_pollution(tracts, stations, args.figure_dir / POLLUTION_FIGURE, config),
            plot_priority(scored, args.figure_dir / PRIORITY_FIGURE, config),
        )
        logger.info("")
        for path in paths:
            logger.info("figure: %s", display_path(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
