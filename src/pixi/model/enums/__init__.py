from enum import StrEnum

from pixi.model.enums.messages import Messages


class Platform(StrEnum):
    DISCORD = "discord"
    TELEGRAM = "telegram"
    API = "api"


class ChatRole(StrEnum):
    SYSTEM = "system"
    ASSISTANT = "assistant"
    USER = "user"
    TOOL = "tool"


class ChannelType(StrEnum):
    PRIVATE = "private"
    GROUP = "group"
    TEXT = "text"
    UNKNOWN = "unknown"
