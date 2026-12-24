#
# Copyright (C) 2026 John Garner <segfaultcoredump@gmail.com>
#
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
"""PikaReader4Pi's logging: a persistent log file, rotated on every start, plus stdout (the journal).

The other modules just use logging.getLogger(__name__). Their records go into a queue, and one
listener thread does all the writing, so a slow SD card can't delay the thread that logs (the LCD
clock writer, a button's worker, lgpio's callback thread).

    Log.init()                      # first thing: records are collected from here on
    Log.start(CONFIG["Logging"])    # once the config is loaded: writes them, and everything after
"""

import atexit
import logging
import os
import queue
import sys
import threading
from logging.handlers import QueueHandler, QueueListener, RotatingFileHandler
from pathlib import Path

LEVELS = {"debug": logging.DEBUG, "info": logging.INFO, "warning": logging.WARNING, "error": logging.ERROR}
DEFAULT_KEEP = 5
MAX_BYTES = 10_000_000      # a run's log this big is rotated too, so it can't fill the SD card

FILE_FORMAT = "%(asctime)s.%(msecs)03d %(levelname)-7s [%(threadName)s] %(message)s"
JOURNAL_FORMAT = "%(levelname)-7s [%(threadName)s] %(message)s"     # the journal adds its own time
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

log = logging.getLogger(__name__)

_queue = queue.SimpleQueue()
_listener = None


def init():
    """Start collecting log records. Nothing is written until start()."""
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(QueueHandler(_queue))
    # These libraries log every request and websocket frame at debug level
    for name in ("urllib3", "websockets", "asyncio"):
        logging.getLogger(name).setLevel(logging.WARNING)
    sys.excepthook = _log_uncaught
    threading.excepthook = _log_uncaught_in_thread
    atexit.register(_stop)


def start(settings=None):
    """Write the collected records, and all later ones, to stdout and the log file.
    `settings` is the [Logging] config table; None (the config couldn't be loaded) means stdout only.
    A bad setting or an unwritable file is logged, and never raises."""
    global _listener
    if _listener is not None:
        return
    settings = settings or {}

    level_name = str(settings.get("level", "info")).strip().lower()
    level = LEVELS.get(level_name)
    if level is None:
        log.warning("Logging level %r is not one of %s; using info", level_name, ", ".join(LEVELS))
        level = logging.INFO
    try:
        keep = max(1, int(settings.get("keep", DEFAULT_KEEP)))
    except (TypeError, ValueError):
        log.warning("Logging keep must be a number; using %d", DEFAULT_KEEP)
        keep = DEFAULT_KEEP

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(logging.Formatter(JOURNAL_FORMAT if "JOURNAL_STREAM" in os.environ else FILE_FORMAT,
                                           DATE_FORMAT))
    handlers = [console]

    path = str(settings.get("file", "")).strip()
    if path:
        try:
            handlers.append(_open_file(path, keep))
        except (OSError, RuntimeError) as ex:   # RuntimeError: no home directory for "~"
            log.warning("Can't write the log file %s (%s); logging to stdout only", path, ex)

    for handler in handlers:
        handler.setLevel(level)     # also filters the records collected before the level was known
    logging.getLogger().setLevel(level)
    _listener = QueueListener(_queue, *handlers, respect_handler_level=True)
    _listener.start()


def _open_file(path, keep):
    path = Path(path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(path, maxBytes=MAX_BYTES, backupCount=keep, encoding="utf-8")
    try:
        if path.stat().st_size > 0:
            handler.doRollover()    # every run starts a new file
    except OSError:
        handler.close()
        raise
    handler.setFormatter(logging.Formatter(FILE_FORMAT, DATE_FORMAT))
    return handler


def _stop():
    if _listener is None:
        start()     # exiting before the config was loaded: still show what was collected
    _listener.stop()


def _log_uncaught(exc_type, exc, tb):
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc, tb)
        return
    log.critical("Uncaught exception", exc_info=(exc_type, exc, tb))


def _log_uncaught_in_thread(args):
    if issubclass(args.exc_type, SystemExit):
        return
    log.critical("Uncaught exception in thread %s", args.thread.name if args.thread else "?",
                 exc_info=(args.exc_type, args.exc_value, args.exc_traceback))
