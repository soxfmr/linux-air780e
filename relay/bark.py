import logging
import traceback
import requests
from typing import Optional, Callable

# Set a default Bark server URL. Replace with your self-hosted instance if applicable.
# The endpoint format is typically: https://<bark_server_address>/<device_key>/<title>/<content>
DEFAULT_BARK_BASE_URL = "https://api.day.app"


class BarkRelay:
    """
    Relays SMS data as a push notification using the Bark service.

    Bark requires a device key to send notifications to a specific device.
    """

    def __init__(
        self,
        device_key: str,
        base_url: str = DEFAULT_BARK_BASE_URL,
        proxy: Optional[str] = None,
    ):
        # The base URL for the Bark API (e.g., https://api.day.app)
        self.base_url = base_url.rstrip("/")
        # The unique key for the target iOS device
        self.device_key = device_key
        self.logger = logging.getLogger(__name__)

        self.proxies = None
        if proxy:
            self.proxies = {
                "http": proxy,
                "https": proxy,
            }

    def send_sms_to_bark(self, sms_data: dict):
        """
        Sends the formatted SMS message as a Bark push notification.
        """
        try:
            # Format the message components (title and content)
            title, content = self._format_message(sms_data)

            # Construct the full URL for the Bark API endpoint
            # Format: {base_url}/{device_key}/{title}/{content}
            # Note: Content and Title must be URL-encoded, which requests handles for the path
            url = f"{self.base_url}/{self.device_key}/{title}/{content}"

            # Bark API is simpler; typically just a GET or POST to the formatted URL
            # We use a POST request here for consistency, though GET is also common for Bark
            response = requests.post(url, proxies=self.proxies)
            response.raise_for_status()

            # Check the response body for a successful status from Bark (e.g., {"code": 200})
            if response.json().get("code") == 200:
                return True
            else:
                self.logger.error(f"Bark server reported an error: {response.text}")
                return False

        except Exception as e:
            self.logger.error(f"Bark send failed: {str(e)}")
            self.logger.error(
                "".join(traceback.TracebackException.from_exception(e).format())
            )
            return False

    def _format_message(self, sms_data: dict) -> tuple[str, str]:
        """
        Formats the SMS data into a title and content for the Bark notification.
        """
        # The title of the notification will focus on who and when
        title = f"New SMS from {sms_data.get('sender', 'Unknown Sender')}"

        # The content will be the main message body plus details
        content = (
            f"To: {sms_data.get('receiver', 'Unknown number')}\n"
            f"Time: {sms_data.get('timestamp', 'Unknown time')}\n"
            "\n"
            f"{sms_data.get('message', 'No message content.')}"
        )
        return title, content


# --- Factory Function for creating the callback handler ---


def create_callback(
    device_key: str, base_url: str, proxy: str
) -> Callable[[dict], None]:
    """
    Creates a callback function that handles the SMS data and sends it via Bark.

    :param device_key: Your unique Bark device key.
    :param base_url: The URL of the Bark server.
    :param proxy: Optional proxy string.
    :return: A callable function (sms: dict) -> None
    """

    def bark_handler(sms: dict) -> None:
        # A new instance is created for each call, similar to the Telegram example.
        # For performance, in a real application, you might create the instance once outside
        # the handler and pass it in, but this adheres to your original pattern.
        bark = BarkRelay(device_key, base_url, proxy)
        bark.send_sms_to_bark(sms)

    return bark_handler
