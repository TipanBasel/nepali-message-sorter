"""Read the message files. They are plain text, so anybody can add messages."""

from pathlib import Path

DATA = Path(__file__).parent.parent / "data"
UNKNOWN = "unknown"
GROUPS = ["order_status", "cancel_order", "refund", "payment", "technical", "account",
          "product_info", "talk_to_person", UNKNOWN]


def read_messages(path: Path) -> tuple[list[str], list[str]]:
    """Return the messages and the group of each one."""
    messages, groups, group = [], [], None
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            group = line[1:-1]
            if group not in GROUPS:
                raise ValueError(f"{path.name}, line {number}: unknown group '{group}'")
        elif group is None:
            raise ValueError(f"{path.name}, line {number}: a message has no group above it")
        else:
            messages.append(line)
            groups.append(group)
    return messages, groups


def save_message(path: Path, message: str, group: str) -> None:
    """Add one real message. Line breaks are removed, so it cannot look like a group name."""
    text = " ".join(message.split()).lstrip("#[ ")
    with path.open("a", encoding="utf-8") as file:
        file.write(f"[{group}]\n{text}\n")
