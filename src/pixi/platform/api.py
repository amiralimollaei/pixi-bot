import asyncio
import logging
import os
from dataclasses import dataclass
from io import BufferedIOBase
from typing import IO, Any, Callable, Protocol, cast

from pixi.caching import MediaCacheProvider, UnsupportedMediaException
from pixi.interfaces.platform import PlatformMessage, PlatformProvider
from pixi.model.enums import ChannelType, Platform
from pixi.model.platform import PlatformEnvironment, PlatformMessageAuthor

SUPPORTED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}

SUPPORTED_AUDIO_TYPES = {
    "audio/mp3",
    "audio/aac",
    "audio/ogg",
    "audio/flac",
    "audio/opus",
    "audio/wav",
}


# TODO: implement protocol in a seperate module
class PixiAPIClientProtocol(Protocol):
    """
    # Universal Social Media API Client Protocol

    Forums have channels inside them, channels have messages inside them
    Messages have attachments, and reference (the message it replies to)
    Channels have states (is_typing, title, members, etc.)

    ## what is a forum?

    the chatbot has cross-channel context in all the channels inside a forum, if multiple
    channels with distinct topics are related to each other inside the social media platform,
    they are a forum

    NOTE: the forum/channel/message ids don't have to match the ids assigned by the platform, they may be simulated or random, but they much remain constsant for future references.
    """

    # === Message & Attachment ===

    async def send_message(self, content: str, forum_id: int, channel_id: int) -> dict:
        """
        POST /v1/forums/{forum_id}/channels/{channel_id}/messages

        DATA: content
        """
        ...

    async def react_message(
        self, emoji: str, forum_id: int, channel_id: int, message_id: int
    ) -> dict:
        """
        POST /v1/forums/{forum_id}/channels/{channel_id}/messages/{message_id}/react

        DATA: emoji
        """
        ...

    async def edit_message(
        self, content: str, forum_id: int, channel_id: int, message_id: int
    ) -> dict:
        """
        PATCH /v1/forums/{forum_id}/channels/{channel_id}/messages/{message_id}

        DATA: content
        """
        ...

    async def delete_message(
        self, forum_id: int, channel_id: int, message_id: int
    ) -> dict:
        """
        DELETE /v1/forums/{forum_id}/channels/{channel_id}/messages/{message_id}
        """
        ...

    async def fetch_message_attachments(
        self, forum_id: int, channel_id: int, message_id: int
    ) -> list[dict]:
        """
        GET /v1/forums/{forum_id}/channels/{channel_id}/messages/{message_id}/attachments
        """
        ...

    async def fetch_message_attachment(
        self, forum_id: int, channel_id: int, message_id: int, attachment_id: int
    ) -> bytes:
        """
        GET /v1/forums/{forum_id}/channels/{channel_id}/messages/{message_id}/attachments/{attachment_id}
        """
        ...

    async def fetch_message_reference(
        self, forum_id: int, channel_id: int, message_id: int
    ) -> dict:
        """
        GET /v1/forums/{forum_id}/channels/{channel_id}/messages/{message_id}/reference
        """
        ...

    # === Channel ===

    async def channel_typing(self, forum_id: int, channel_id: int) -> dict:
        """
        POST /v1/forums/{forum_id}/channels/{channel_id}/typing
        """
        ...

    async def fetch_forum(self, forum_id: int) -> dict:
        """
        GET /v1/forums/{forum_id}
        """
        ...

    async def fetch_channel(self, forum_id: int, channel_id: int) -> dict:
        """
        GET /v1/forums/{forum_id}/channels/{channel_id}
        """
        ...

    async def fetch_channel_history(self, forum_id: int, channel_id: int) -> list[dict]:
        """
        GET /v1/forums/{forum_id}/channels/{channel_id}/messages

        returns the last 100 messages in a channel
        """
        ...

    # === functional ===

    async def wait_until_ready(self): ...

    def register_on_message_callback(self, fn: Callable): ...

    def register_on_slash_command_callback(
        self, fn: Callable, name: str, description: str | None = None
    ) -> Callable: ...


class PixiAPIClient(PixiAPIClientProtocol):
    def __init__(self, token: str | None) -> None:
        self.token = token

    async def send_message(self, content: str, forum_id: int, channel_id: int) -> dict:
        raise NotImplementedError

    async def react_message(
        self, emoji: str, forum_id: int, channel_id: int, message_id: int
    ) -> dict:
        raise NotImplementedError

    async def edit_message(
        self, content: str, forum_id: int, channel_id: int, message_id: int
    ) -> dict:
        raise NotImplementedError

    async def delete_message(
        self, forum_id: int, channel_id: int, message_id: int
    ) -> dict:
        raise NotImplementedError

    async def fetch_message_attachments(
        self, forum_id: int, channel_id: int, message_id: int
    ) -> list[dict]:
        raise NotImplementedError

    async def fetch_message_attachment(
        self, forum_id: int, channel_id: int, message_id: int, attachment_id: int
    ) -> bytes:
        raise NotImplementedError

    async def fetch_message_reference(
        self, forum_id: int, channel_id: int, message_id: int
    ) -> dict:
        raise NotImplementedError

    async def channel_typing(self, forum_id: int, channel_id: int) -> dict:
        raise NotImplementedError

    async def fetch_forum(self, forum_id: int) -> dict:
        raise NotImplementedError

    async def fetch_channel(self, forum_id: int, channel_id: int) -> dict:
        raise NotImplementedError

    async def fetch_channel_history(self, forum_id: int, channel_id: int) -> list[dict]:
        raise NotImplementedError

    async def wait_until_ready(self):
        raise NotImplementedError

    def register_on_message_callback(self, fn: Callable[..., Any]):
        raise NotImplementedError

    def register_on_slash_command_callback(
        self, fn: Callable[..., Any], name: str, description: str | None = None
    ) -> Callable[..., Any]:
        raise NotImplementedError


@dataclass(frozen=True)
class PixiAPIMessage(PlatformMessage):
    content: str | None
    author: PlatformMessageAuthor
    id: int
    environment: PlatformEnvironment
    is_bot_mentioned: bool

    provider: "PixiAPIProvider"
    platform: Platform = Platform.API

    @classmethod
    def from_provider(
        cls, origin: dict[str, dict | str | int], *, provider: "PixiAPIProvider"
    ) -> "PixiAPIMessage":
        author: dict[str, str | int] = origin.get("author")  # pyright: ignore[reportAssignmentType]
        environment: dict[str, str | int] = origin.get("environment")  # pyright: ignore[reportAssignmentType]
        chat_type = ChannelType.UNKNOWN
        match environment["channel_type"]:
            case "private":
                chat_type = ChannelType.PRIVATE
            case "group":
                chat_type = ChannelType.GROUP
            case "text":
                chat_type = ChannelType.TEXT

        return PixiAPIMessage(
            content=origin["content"],  # pyright: ignore[reportArgumentType]
            author=PlatformMessageAuthor(
                id=author["id"],  # pyright: ignore[reportArgumentType]
                first_name=author["first_name"],  # pyright: ignore[reportArgumentType]
                last_name=author["last_name"],  # pyright: ignore[reportArgumentType]
                display_name=author["display_name"],  # pyright: ignore[reportArgumentType]
                mention=author["mention"],  # pyright: ignore[reportArgumentType]
                is_self=author["is_self"],  # pyright: ignore[reportArgumentType]
            ),
            id=origin["id"],  # pyright: ignore[reportArgumentType]
            environment=PlatformEnvironment(
                channel_id=environment["channel_id"],  # pyright: ignore[reportArgumentType]
                channel_name=environment["channel_name"],  # pyright: ignore[reportArgumentType]
                channel_type=chat_type,
                forum_id=environment["forum"]["id"] if environment.get("forum") else -1,  # pyright: ignore[reportArgumentType, reportIndexIssue]
                is_forum="forum" in environment.keys(),
            ),
            provider=provider,
            is_bot_mentioned=origin["is_bot_mentioned"],  # pyright: ignore[reportArgumentType]
        )

    async def send(self, content: str) -> "PixiAPIMessage":
        return self.from_provider(
            await self.provider.client.send_message(
                content,
                forum_id=self.environment.forum_id,
                channel_id=self.environment.channel_id,
            ),
            provider=self.provider,
        )

    async def edit(self, content: str) -> "PixiAPIMessage":
        return self.from_provider(
            await self.provider.client.edit_message(
                content,
                forum_id=self.environment.forum_id,
                channel_id=self.environment.channel_id,
                message_id=self.id,
            ),
            provider=self.provider,
        )

    async def delete(self):
        return self.from_provider(
            await self.provider.client.delete_message(
                forum_id=self.environment.forum_id,
                channel_id=self.environment.channel_id,
                message_id=self.id,
            ),
            provider=self.provider,
        )

    async def typing(self):
        await self.provider.client.channel_typing(
            forum_id=self.environment.forum_id, channel_id=self.environment.channel_id
        )

    async def has_media(self) -> bool:
        if self.provider.media_cache is None:
            return False

        for attachment in await self.provider.client.fetch_message_attachments(
            forum_id=self.environment.forum_id,
            channel_id=self.environment.channel_id,
            message_id=self.id,
        ):
            if attachment["content_type"] in (
                SUPPORTED_IMAGE_TYPES | SUPPORTED_AUDIO_TYPES
            ):
                return True

        return False

    async def fetch_images(self) -> list[bytes]:
        if self.provider.media_cache is None:
            return []

        attachments = []
        for attachment in await self.provider.client.fetch_message_attachments(
            forum_id=self.environment.forum_id,
            channel_id=self.environment.channel_id,
            message_id=self.id,
        ):
            if attachment["content_type"] in SUPPORTED_IMAGE_TYPES:
                attachments.append(
                    self.provider.media_cache.cache_image(
                        await self.provider.client.fetch_message_attachment(
                            forum_id=self.environment.forum_id,
                            channel_id=self.environment.channel_id,
                            message_id=self.id,
                            attachment_id=attachment["id"],
                        )
                    )
                )
        return attachments

    async def fetch_audio(self) -> list[bytes]:
        if self.provider.media_cache is None:
            return []
        assert self.provider.client, "pixi api client not initialized"

        attachments = []
        for attachment in await self.provider.client.fetch_message_attachments(
            forum_id=self.environment.forum_id,
            channel_id=self.environment.channel_id,
            message_id=self.id,
        ):
            if attachment["content_type"] in SUPPORTED_AUDIO_TYPES:
                attachments.append(
                    self.provider.media_cache.cache_audio(
                        await self.provider.client.fetch_message_attachment(
                            forum_id=self.environment.forum_id,
                            channel_id=self.environment.channel_id,
                            message_id=self.id,
                            attachment_id=attachment["id"],
                        )
                    )
                )
        return attachments

    async def fetch_reference(self) -> "PixiAPIMessage | None":
        assert self.provider.client, "pixi api client not initialized"
        maybe_reference: dict = await self.provider.client.fetch_message_reference(
            forum_id=self.environment.forum_id,
            channel_id=self.environment.channel_id,
            message_id=self.id,
        )
        return (
            self.from_provider(maybe_reference["message"], provider=self.provider)
            if "message" in maybe_reference.keys()
            else None
        )

    async def add_reaction(self, emoji: str):
        assert self.provider.client, "pixi api client not initialized"
        await self.provider.client.react_message(
            emoji,
            forum_id=self.environment.forum_id,
            channel_id=self.environment.channel_id,
            message_id=self.id,
        )

    async def send_file(self, filepath: str, filename: str, caption: str | None = None):
        raise NotImplementedError()

    async def get_forum_info(self) -> dict:
        assert self.provider.client, "pixi api client not initialized"
        if not self.environment.is_forum:
            return dict()
        return await self.provider.client.fetch_forum(
            forum_id=self.environment.forum_id
        )

    async def get_thread_info(self, message: PlatformMessage) -> dict:
        raise NotImplementedError


class PixiAPIProvider(PlatformProvider):
    def __init__(self, *, media_cache: MediaCacheProvider | None = None):
        self.media_cache = media_cache
        self.logger = logging.getLogger(self.__class__.__name__)

        self.platform = Platform.API

        self.token = os.getenv("PIXI_API_TOKEN")  # might be none
        # TODO: implement client
        self.client: PixiAPIClientProtocol = PixiAPIClient(token=self.token)

    async def start_async(self):
        """Start the API bot asynchronously."""
        # the bot should already be runnning at this point

    async def close_async(self):
        """Close the API bot asynchronously."""
        # the bot remains online (client only handles requests to the bot, we may have redundent clients to pick up requests still)

    async def wait_until_ready(self):
        """Wait until the bot is fully connected and ready."""
        # TODO: await until live websocket connection to the platform api server
        # TODO: implement async method `wait_until_ready` in client and protocol
        await self.client.wait_until_ready()

    def run(self):
        """Run the API bot (blocking)."""
        # the api server should already be running the bot

    def register_on_message_event(self, function: Callable[[PixiAPIMessage], Any]):
        async def on_message(message: dict):
            platform_message = PixiAPIMessage.from_provider(message, provider=self)
            if asyncio.iscoroutinefunction(function):
                return await function(platform_message)
            else:
                return function(platform_message)

        self.client.register_on_message_callback(on_message)

    def register_slash_command(
        self, name: str, function: Callable, description: str | None = None
    ):
        async def slash_command(message: dict):
            platform_message = PixiAPIMessage.from_provider(message, provider=self)
            await function(platform_message)

        self.client.register_on_slash_command_callback(
            slash_command, name=name, description=description
        )

    async def can_read_history(self, forum_id: int, channel_id: int) -> bool:
        channel = await self.client.fetch_channel(
            forum_id=forum_id, channel_id=channel_id
        )
        return "read_history" in channel["permissions"]

    async def is_dm_or_admin(self, message: PlatformMessage) -> bool:
        assert isinstance(message, PixiAPIMessage)
        if message.environment.channel_type == ChannelType.PRIVATE:
            return True
        # TODO: return true if user has admin permissions
        return False

    async def send_video(
        self, chat_id: int, video: IO[bytes], filename: str, caption: str | None = None
    ):
        raise NotImplementedError()

    async def send_file(
        self, chat_id: int, filepath: str, filename: str, caption: str | None = None
    ):
        raise NotImplementedError()

    async def get_user_avatar(self, user_id: int) -> bytes | None:
        """
        Fetches the avatar of a user, caches it, and returns its hash.
        """
        raise NotImplementedError

    async def fetch_channel_history(self, forum_id: int, channel_id: int, n: int = 10):
        messages = []
        async for message in await self.client.fetch_channel_history(
            forum_id, channel_id
        ):  # type: ignore
            message = PixiAPIMessage.from_provider(message, provider=self)
            messages.append(
                dict(
                    from_user=message.author.display_name or "unknown",
                    message_text=message.content,
                )
            )

        return messages[::-1]
