from enum import StrEnum

from pixi.model.enums.messages import Messages


class Platform(StrEnum):
    DISCORD = "discord"
    TELEGRAM = "telegram"
    TELEGRAM_WEBHOOK = "telegram-webhook"


class ChatRole(StrEnum):
    SYSTEM = "system"
    ASSISTANT = "assistant"
    USER = "user"
    TOOL = "tool"


class ChatType(StrEnum):
    PRIVATE = "private"
    GROUP = "group"
    TEXT = "text"
    UNKNOWN = "unknown"
