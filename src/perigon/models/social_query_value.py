"""Type alias for single-string or multi-string social monitor queries."""

from typing import List, Union

from pydantic import StrictStr

SocialQueryValue = Union[StrictStr, List[StrictStr]]
