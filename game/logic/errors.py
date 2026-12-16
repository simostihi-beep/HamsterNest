"""Game rule errors shared by logic and routes."""

from .. import i18n


class GameError(Exception):
    """A rule was broken. Routes turn it into a JSON error response."""

    def __init__(self, code, **params):
        super().__init__(code)
        self.code = code
        self.params = params

    def to_dict(self):
        data = {
            "code": self.code,
            "message": i18n.t("error." + self.code, **self.params),
        }
        data.update(self.params)
        return data
