from pydantic import BaseModel


class FastAPIAppFlags(BaseModel):
    """
    A model for the FastAPI app flags.
    """

    rate_limit: bool = False
    request_time: bool = False
