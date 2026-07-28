"""Tiny YAML subset used only to run skill-creator's local quick validator."""


class YAMLError(Exception):
    pass


def safe_load(source: str):
    result = {}
    for raw_line in source.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise YAMLError(f"unsupported YAML line: {raw_line}")
        key, value = line.split(":", 1)
        value = value.strip()
        if value.startswith(("\"", "'")) and value.endswith(value[0]):
            value = value[1:-1]
        result[key.strip()] = value
    return result
