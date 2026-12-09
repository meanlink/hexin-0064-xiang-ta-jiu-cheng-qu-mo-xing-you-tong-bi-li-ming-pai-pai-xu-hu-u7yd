from typing import Annotated

from pydantic import BaseModel,Field,StringConstraints

Code=Annotated[str,StringConstraints(pattern=r"^[A-Z0-9-]{3,20}$")]


class Checkout(BaseModel):
    plate_code:Code
    checkout_notch:Code


class Proof(BaseModel):
    notch_read:Code
    legibility:Annotated[float,Field(ge=0,le=1,allow_inf_nan=False)]
    mirrored:bool
