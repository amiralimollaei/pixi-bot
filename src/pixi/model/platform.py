from dataclasses import dataclass

from pixi.model.enums import ChannelType


@dataclass(frozen=True)
class PlatformMessageAuthor:
    id: int
    first_name: str
    last_name: str
    display_name: str
    mention: str
    is_self: bool


@dataclass(frozen=True)
class PlatformEnvironment:
    channel_id: int
    channel_name: str
    channel_type: ChannelType
    forum_id: int
    is_forum: bool
