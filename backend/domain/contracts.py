from typing import Annotated

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

Code=Annotated[str,StringConstraints(pattern=r"^[A-Z0-9-]{3,20}$")]


class Checkout(BaseModel):
    plate_code:Code
    checkout_notch:Code


class Proof(BaseModel):
    notch_read:Code
    legibility:Annotated[float,Field(ge=0,le=1,allow_inf_nan=False)]
    mirrored:bool


class InterchangeOrderRequest(BaseModel):
    """联展单：一张单为两柜配牌。

    主柜/副柜代码接受几种常见命名；也可以直接给 ``models`` 两个代码
    （顺序即主柜、副柜）。``order_no`` 是幂等键，中断重试必须沿用同一单号。
    """

    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    order_no: str = Field(
        min_length=1,
        max_length=64,
        validation_alias=AliasChoices(
            "order_no", "order", "order_number", "sheet_no", "idempotency_key"
        ),
    )
    main_model_code: Code | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "main_model_code", "main_code", "primary_model_code",
            "primary_code", "main",
        ),
    )
    secondary_model_code: Code | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "secondary_model_code", "secondary_code", "second_model_code",
            "secondary", "second", "side_model_code",
        ),
    )
    models: list[Code] | None = Field(default=None, max_length=2)
    cabinet_codes: list[Code] | None = Field(default=None, max_length=2)
    boxes: list[Code] | None = Field(default=None, max_length=2)

    @model_validator(mode="after")
    def _resolve_cabinets(self):
        if self.main_model_code and self.secondary_model_code:
            return self
        pair = self.models or self.cabinet_codes or self.boxes
        if pair and len(pair) == 2:
            self.main_model_code = self.main_model_code or pair[0]
            self.secondary_model_code = self.secondary_model_code or pair[1]
            return self
        raise ValueError(
            "Provide main_model_code and secondary_model_code "
            "(or a models/cabinet_codes/boxes list with exactly two cabinet codes)"
        )
