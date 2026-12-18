class AdNetwork:
    """Client for an ad network that personalises ads from viewing history."""

    def __init__(self, api_key):
        self.api_key = api_key

    def track(self, user_id, **event):
        pass  # sends the event to the ad network

    def targeted_for(self, user_id):
        return {"creative": "..."}
