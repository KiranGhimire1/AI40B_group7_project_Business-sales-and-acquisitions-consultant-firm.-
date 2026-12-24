from app.controllers import VoiceController
from app.routes.base_routes import POST, BaseRoutes


class VoiceRoutes(BaseRoutes):
    """Speaking to the assistant."""

    NAME = "voice"
    CONTROLLER = VoiceController

    def _register(self, controller):
        self._private("/api/voice/wake", "wake", controller.wake, POST)
        self._private("/api/voice/hear", "hear", controller.hear, POST)
        self._private("/api/voice/say", "say", controller.say, POST)
