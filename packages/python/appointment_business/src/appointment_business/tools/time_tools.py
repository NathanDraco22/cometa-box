from datetime import UTC, datetime


class TimeTools:
    @staticmethod
    def get_now_in_milliseconds() -> int:
        """Return the current UTC time as Unix milliseconds."""
        return int(datetime.now(UTC).timestamp() * 1000)
