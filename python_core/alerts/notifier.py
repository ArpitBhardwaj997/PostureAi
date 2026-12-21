"""Delivers an alert as a desktop notification and/or a sound.

The core stays UI-free: the desktop app passes in the real implementations
(system-tray message, QSoundEffect). Without them alerts are just printed.
"""


class Notifier:
    def __init__(self, show_message=None, play_sound=None):
        self.show_message = show_message
        self.play_sound = play_sound

    def notify(self, alert: dict, settings: dict):
        if settings.get("notifications_enabled", True):
            if self.show_message:
                self.show_message("PostureAI", alert["message"])
            else:
                print(f"[PostureAI] {alert['message']}")
        if settings.get("sound_enabled", True) and self.play_sound:
            self.play_sound()
