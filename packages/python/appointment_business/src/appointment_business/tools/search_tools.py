class SearchTools:
    @staticmethod
    def generate_prefixes(*texts: str | None) -> list[str]:
        """Build the ``searchPrefixes`` list from one or more text fields.

        Every word is lowercased and all of its prefixes are collected, so the
        MongoDB text index can match partial words.
        """
        prefixes: set[str] = set()

        for text in texts:
            if not text:
                continue
            for word in text.lower().split():
                for index in range(1, len(word) + 1):
                    prefixes.add(word[:index])

        return sorted(prefixes)
