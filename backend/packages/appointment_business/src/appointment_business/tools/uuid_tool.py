import uuid


class UuidTool:
    @staticmethod
    def generate_uuid() -> str:
        """Generate a new UUID v4 as string."""
        return str(uuid.uuid4())
