#!/usr/bin/env python3

import datetime
import os


def timezone_name() -> str:
    return os.environ.get("MEETING_TIMEZONE", "UTC")


def today() -> str:
    return datetime.date.today().isoformat()
