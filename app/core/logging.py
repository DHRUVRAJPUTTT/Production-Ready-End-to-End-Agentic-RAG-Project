import logging #Imports Python's built-in logging module.

def configure_logging() -> None: 
    #Defines a function that configures application logging.
    # -> None means the function is not intended to return a value.
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
#level=logging.INFO: Displays INFO-level messages and more serious messages such as WARNING, ERROR, and CRITICAL.