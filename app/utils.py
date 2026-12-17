import ipaddress
import re

def validate_target(value: str) -> str:
    value = value.strip()
    if not value or len(value) > 253:
        raise ValueError("Enter a valid hostname or IP address.")
    if any(c in value for c in (" ", ";", "&", "|", "`", "$", ">", "<", "\n", "\r")):
        raise ValueError("Target contains invalid characters.")
    try:
        ipaddress.ip_address(value)
        return value
    except ValueError:
        pass
    if not re.fullmatch(r"(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)(?:\.(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?))*", value):
        raise ValueError("Enter a hostname such as example.com or a valid IP address.")
    return value

def classify_command_status(returncode: int, output: str) -> str:
    text = output.lower()
    if returncode == 0:
        return "PASS"
    if any(x in text for x in ("could not find host", "name or service not known", "no such host", "server failed")):
        return "FAIL"
    return "WARNING"
