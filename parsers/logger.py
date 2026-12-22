import logging
import sys

from hytils import purple, yellow, red

parsers_logger: logging.Logger = logging.getLogger("mco_parser")

_LEVEL_COLORS = {
    logging.ERROR: red,
    logging.WARNING: yellow,
    logging.DEBUG: purple,
}


class ColorIndentFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        levelname = record.levelname
        indent = " " * len(f"[{levelname}] ")

        color = _LEVEL_COLORS.get(record.levelno)
        if color:
            record.levelname = color(levelname)

        try:
            return super().format(record).replace("\n", "\n" + indent)
        finally:
            record.levelname = levelname


if not parsers_logger.handlers:
    _handler = logging.StreamHandler(sys.stdout)
    _handler.setFormatter(ColorIndentFormatter("[%(levelname)s] %(message)s"))
    parsers_logger.addHandler(_handler)


parsers_logger.propagate = False
# parsers_logger.setLevel(logging.DEBUG)


__all__ = [
    "parsers_logger"
]

