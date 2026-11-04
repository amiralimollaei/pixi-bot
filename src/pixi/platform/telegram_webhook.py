"""Telegram delivery through an HTTPS reverse proxy instead of long polling."""

import asyncio
import os
import re
from urllib.parse import urlsplit

from pixi.caching import MediaCacheProvider
from pixi.platform.telegram import TelegramProvider


class TelegramWebhookProvider(TelegramProvider):
    """Share Telegram messages and histories while accepting authenticated webhooks."""

    def __init__(self, *, media_cache: MediaCacheProvider | None = None):
        self.webhook_url = os.getenv("TELEGRAM_WEBHOOK_URL", "")
        try:
            url = urlsplit(self.webhook_url)
            valid_url = (
                url.scheme == "https"
                and bool(url.hostname)
                and url.username is None
                and url.password is None
                and not url.query
                and not url.fragment
            )
            # Accessing port also validates malformed or out-of-range URL ports.
            url.port
        except ValueError:
            valid_url = False
        if not valid_url:
            raise RuntimeError(
                "TELEGRAM_WEBHOOK_URL must be a public HTTPS URL without credentials, "
                "a query string, or a fragment."
            )

        self.webhook_secret = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
        if re.fullmatch(r"[A-Za-z0-9_-]{1,256}", self.webhook_secret) is None:
            raise RuntimeError(
                "TELEGRAM_WEBHOOK_SECRET must contain 1-256 letters, digits, "
                "underscores, or hyphens."
            )
        try:
            self.port = int(os.getenv("PORT", "8080"))
        except ValueError as error:
            raise RuntimeError("PORT must be an integer from 1 to 65535.") from error
        if not 1 <= self.port <= 65535:
            raise RuntimeError("PORT must be an integer from 1 to 65535.")

        # PTB inserts url_path into a Tornado route regex; keep the URL path literal.
        self.webhook_path = re.escape(url.path or "/")
        super().__init__(media_cache=media_cache)

    async def _start_updates(self):
        updater = self.application.updater
        assert updater is not None
        await updater.start_webhook(
            listen="0.0.0.0",
            port=self.port,
            url_path=self.webhook_path,
            webhook_url=self.webhook_url,
            secret_token=self.webhook_secret,
            allowed_updates=["message"],
            drop_pending_updates=False,
        )
        # Keep the registration on shutdown so Telegram can wake a sleeping service.

    def run(self):
        """Run the webhook transport when used without PixiClient."""

        async def serve():
            try:
                await self.start_async()
            finally:
                await self.close_async()

        asyncio.run(serve())
