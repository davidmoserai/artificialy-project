class MapParseError(Exception):
    """The uploaded file does not describe a valid map."""


class UnsupportedMapFormatError(Exception):
    """The uploaded file's extension does not name a supported map format."""
