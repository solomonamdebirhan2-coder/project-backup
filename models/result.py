"""TEMPORARY Result placeholder for local testing.

Replace this import with Member B's shared Result class when their contract
is available. Keep success/message/data compatible with RegistrationService.
"""


class Result:
    def __init__(self, success, message, data=None):
        self.success = success
        self.message = message
        self.data = data
