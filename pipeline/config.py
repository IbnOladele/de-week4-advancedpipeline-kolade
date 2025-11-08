from configparser import ConfigParser
import logging

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())

file = 'pipeline.ini'
config = ConfigParser()
logger.debug("Attempting to read configuration file: %s", file)
config.read(file)


class ConfigManager:
    """
    Thin wrapper around the module-level ConfigParser.

    Attributes:
        config: reference to the module-level ConfigParser instance.
    """
    config = ConfigParser()
    def __init__(self):         #Initialize ConfigManager
        self.config = config
        logger.debug("ConfigManager initialized; using module-level ConfigParser")

    @property
    def get_url(self) -> str:           #
        """
        Return the `base_url` found in the 'data' section.

        Returns:
            The value of data.base_url as stored in the parsed INI file.
        """
        logger.debug("Attempting to retrieve 'data.base_url' from config")
        base_url = self.config["data"]["base_url"]
        logger.info("Retrieved base_url from config: %s", base_url)
        return base_url
