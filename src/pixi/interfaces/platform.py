from typing import Callable, Protocol

from pixi.model.enums import ChannelType, Platform
from pixi.model.platform import PlatformEnvironment, PlatformMessageAuthor


class PlatformMessage(Protocol):
    """Platform-neutral message contract with shared chat metadata helpers."""

    content: str | None
    author: PlatformMessageAuthor
    id: int
    environment: PlatformEnvironment
    is_bot_mentioned: bool

    platform: Platform

    async def send(self, content: str) -> "PlatformMessage": ...

    async def edit(self, content: str) -> "PlatformMessage | None": ...

    async def delete(self) -> None: ...

    async def typing(self) -> None: ...

    async def has_media(self) -> bool: ...

    async def fetch_images(self) -> list[bytes]: ...

    async def fetch_audio(self) -> list[bytes]: ...

    async def fetch_reference(self) -> "PlatformMessage | None": ...

    async def add_reaction(self, emoji: str) -> None: ...

    async def send_file(
        self, filepath: str, filename: str, caption: str | None = None
    ) -> None: ...

    @property
    def environment_id(self) -> str:
        if self.environment.is_forum:
            return f"forum#{self.environment.forum_id}"
        return f"chat#{self.environment.channel_id}"

    def get_channel_info(self) -> dict:
        return {
            "type": self.environment.channel_type,
            "name": self.environment.channel_name,
            "id": self.environment.channel_id,
        }

    async def get_forum_info(self) -> dict: ...

    async def get_thread_info(self) -> dict: ...


class PlatformProvider(Protocol):
    """Platform provider contract with shared realtime metadata assembly."""

    platform: Platform

    def __init__(self): ...

    def run(self) -> None: ...

    async def start_async(self) -> None: ...

    async def close_async(self) -> None: ...

    async def wait_until_ready(self) -> None: ...

    def register_on_message_event(self, function: Callable) -> None: ...

    def register_slash_command(
        self, name: str, function: Callable, description: str | None = None
    ) -> None: ...

    async def get_realtime_data(self, message: PlatformMessage) -> dict:
        data = dict(platform=self.platform, chat_info=message.get_channel_info())
        if guild_info := await message.get_forum_info():
            data["guild_info"] = guild_info
        if thread_info := await message.get_thread_info():
            data["thread_info"] = thread_info
        return data

    async def can_read_history(self, chat_id: int) -> bool: ...

    def is_message_from_the_bot(self, message: PlatformMessage) -> bool:
        return message.author.is_self

    def is_bot_mentioned(self, message: PlatformMessage) -> bool:
        return message.is_bot_mentioned

    async def is_dm_or_admin(self, message: PlatformMessage) -> bool: ...

    async def send_file(
        self, chat_id: int, filepath: str, filename: str, caption: str | None = None
    ) -> None: ...

    async def get_user_avatar(self, user_id: int) -> bytes | None: ...

    async def fetch_channel_history(
        self, channel_id: int, n: int = 10
    ) -> list[dict]: ...
