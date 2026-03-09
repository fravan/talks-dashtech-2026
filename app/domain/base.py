from collections.abc import Sequence
from typing import Any, Literal, Self, cast, overload

from pydantic import (
    BaseModel,
    ConfigDict,
    PrivateAttr,
    ValidationError,
    field_validator,
)


class DashdocBaseModel(BaseModel):
    model_config = ConfigDict(validate_assignment=True)

    _last_known_saved_values: Self | None = PrivateAttr(default=None)

    @field_validator("*", mode="wrap")
    @classmethod
    def extract_single_element_list(cls, v: Any, handler, info):
        """Sometimes we receive values wrapped in a single-element list,
        e.g. when using multipart format.

        We need to be able to handle such requests in each case.
        """
        try:
            # First try normal validation
            return handler(v)
        except ValidationError:
            # Check if value is list with exactly one element
            if isinstance(v, Sequence) and len(v) == 1:
                # Retry validation with the single element
                return handler(v[0])
            raise  # if it still fails, raise the original error

    @overload
    def model_dump(
        self, *args, mode: Literal["json"], **kwargs
    ) -> Serialized[Self]: ...

    @overload
    def model_dump(
        self, *args, mode: Literal["python"], **kwargs
    ) -> dict[str, Any]: ...

    @overload
    def model_dump(self, *args, **kwargs) -> dict[str, Any]: ...

    def model_dump(
        self, *args, mode: Literal["json", "python"] | str = "python", **kwargs
    ) -> dict[str, Any]:
        """
        Remove undefined values for `mode="json"`
        """
        data = super().model_dump(*args, mode=mode, **kwargs)
        if mode == "json":
            # Remove serialized undefined values

            data = remove_undefined_values_and_special_keys(data)
        return cast(dict[str, Any], data)

    @classmethod
    def from_request(cls, request: Request) -> Self:
        """Validate the request data using the model
        and instantiate this class using the request data.

        If the request data is invalid, a proper DRF validation error will be raised.
        """
        with responds_for_pydantic_error():
            return cls.model_validate(request.data)

    @classmethod
    def from_request_query_params(cls, request: Request) -> Self:
        """Validate the request data using the model
        and instantiate this class using the request data.

        If the request data is invalid, a proper DRF validation error will be raised.
        """
        with responds_for_pydantic_error():
            return cls.model_validate(request.query_params)

    def set_known_saved_values_to_current(self) -> None:
        """
        ***For repository use only***
        Update the last known saved values to the current model state
        """
        self._last_known_saved_values = self.model_copy(deep=True)  # type: ignore[invalid-assignment]

    @property
    def last_known_saved_values(self) -> Self | None:
        """ "
        ***For repository use only***
        return the last known saved values
        """
        return self._last_known_saved_values  # type: ignore[invalid-return-type]

    def model_copy_deep_update(self, nested_update: dict[str, Any]) -> Self:
        """
        Equivalent to `model_copy(deep=True, update=nested_update)` except it will
        recursively update nested models from dicts in the `nested_update` param.
        Nested models need to be `DashdocBaseModel`s.
        """
        pydantic_updates = {}
        for key, update in nested_update.items():
            value = getattr(self, key)
            if isinstance(update, dict):
                assert isinstance(value, DashdocBaseModel)
                pydantic_updates[key] = value.model_copy_deep_update(update)
            else:
                pydantic_updates[key] = update

        return self.model_copy(
            deep=True,
            update=pydantic_updates,
        )


class DashdocFrozenBaseModel(DashdocBaseModel):
    """
    Dashdoc base model for data that should not be modified
    """

    model_config = ConfigDict(validate_assignment=True, frozen=True)
